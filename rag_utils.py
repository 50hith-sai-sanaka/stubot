import os
import hashlib
import json
from typing import List, Dict, Optional, Any
from langchain_community.document_loaders import PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains import RetrievalQA
from groq import Groq
from langchain.llms.base import LLM
import sqlite3
from langchain.schema import Document
from transformers import AutoModel, AutoTokenizer
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_groq import ChatGroq

# Constants
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
FAISS_INDEX_PATH = "static/faiss_index"
PROCESSED_FILES_CACHE = "static/processed_files_cache.json"
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "mixtral-8x7b-32768"
# Groq LLM Wrapper
class GroqLLM(LLM):
    model: str = "llama-3.3-70b-versatile"
    api_key: str = os.getenv("GROQ_API_KEY")
    temperature: float = 0.7

    @property
    def _llm_type(self) -> str:
        return "groq"

    def _call(self, prompt: str, stop: Optional[List[str]] = None) -> str:
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not found in environment variables.")
        client = Groq(api_key=self.api_key, http_client=None)
        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
        )
        return response.choices[0].message.content.strip()
# Get embeddings model
def get_embeddings():
    try:
        model_name = EMBEDDING_MODEL_NAME
        # Download manually to avoid meta tensor error
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModel.from_pretrained(model_name)
        # Now use LangChain wrapper
        return HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={
                "device": "cpu",
                "trust_remote_code": True  # prevents some meta-tensor issues
            },
            encode_kwargs={"normalize_embeddings": True}
        )
    except Exception as e:
        print(f"Error loading embeddings: {str(e)}")
        return None

# Get file metadata
def get_file_metadata(file_path):
    """Generates metadata for a file including its last modified timestamp and content hash."""
    last_modified = os.path.getmtime(file_path)
    with open(file_path, "rb") as f:
        content_hash = hashlib.md5(f.read()).hexdigest()
    return {
        "file_path": file_path,
        "last_modified": last_modified,
        "content_hash": content_hash
    }

# Load processed files cache
def load_processed_files_cache():
    """Loads the cache of processed files."""
    if os.path.exists(PROCESSED_FILES_CACHE):
        with open(PROCESSED_FILES_CACHE, "r") as f:
            return json.load(f)
    return {}

# Save processed files cache
def save_processed_files_cache(cache):
    """Saves the cache of processed files."""
    with open(PROCESSED_FILES_CACHE, "w") as f:
        json.dump(cache, f, indent=4)

# Load document
def load_document(file_path):
    """Loads a document based on its file extension."""
    _, ext = os.path.splitext(file_path)
    if ext.lower() == ".pdf":
        loader = PyPDFLoader(file_path)
        return loader.load()
    return []

# Chunk document
def chunk_document(documents):
    """Splits documents into smaller chunks."""
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        add_start_index=True,
    )
    return text_splitter.split_documents(documents)

# Get files for a specific unit from the database
def get_unit_files(unit):
    """Get all files for a specific unit from the database."""
    conn = sqlite3.connect('study.db')
    cur = conn.cursor()
    cur.execute("SELECT file_path FROM materials WHERE unit=?", (unit,))
    files = [row[0] for row in cur.fetchall()]
    conn.close()
    
    # Convert relative paths to absolute paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    absolute_paths = []
    for file_path in files:
        # Remove leading slash if present
        if file_path.startswith('/'):
            file_path = file_path[1:]
        absolute_paths.append(os.path.join(base_dir, file_path))
    
    return absolute_paths

# Get FAISS database for a specific unit
def get_unit_faiss_db(unit):
    """Creates or updates a FAISS database for a specific unit."""
    embeddings = get_embeddings()
    if embeddings is None:
        return None
    
    # Get files for the unit
    file_paths = get_unit_files(unit)
    if not file_paths:
        return None
    
    # Create unit-specific paths
    unit_faiss_path = os.path.join(FAISS_INDEX_PATH, unit)
    os.makedirs(unit_faiss_path, exist_ok=True)
    
    processed_cache = load_processed_files_cache()
    documents_to_process = []
    updated_cache = processed_cache.copy()
    
    print(f"Checking files for unit: {unit}")
    for file_path in file_paths:
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            continue
            
        current_metadata = get_file_metadata(file_path)
        cached_metadata = processed_cache.get(file_path)
        
        if not cached_metadata or \
           cached_metadata["last_modified"] != current_metadata["last_modified"] or \
           cached_metadata["content_hash"] != current_metadata["content_hash"]:
            print(f"Processing new or updated file: {file_path}")
            docs = load_document(file_path)
            if docs:
                documents_to_process.extend(chunk_document(docs))
            updated_cache[file_path] = current_metadata
        else:
            print(f"File already processed and up-to-date: {file_path}")
    
    save_processed_files_cache(updated_cache)
    
    db = None
    unit_index_path = os.path.join(unit_faiss_path, "index")
    if os.path.exists(unit_index_path):
        print(f"Loading existing FAISS index for unit: {unit}")
        try:
            db = FAISS.load_local(unit_index_path, embeddings, allow_dangerous_deserialization=True)
        except Exception as e:
            print(f"Error loading FAISS index: {str(e)}")
            # If loading fails, we'll recreate the index
            documents_to_process = []
            for file_path in file_paths:
                if os.path.exists(file_path):
                    docs = load_document(file_path)
                    if docs:
                        documents_to_process.extend(chunk_document(docs))
    
    if documents_to_process:
        print(f"Adding {len(documents_to_process)} documents to FAISS index")
        if db:
            db.add_documents(documents_to_process)
        else:
            db = FAISS.from_documents(documents_to_process, embeddings)
        db.save_local(unit_index_path)
    elif db is None and file_paths:
        print("No documents to process and no existing FAISS index. Creating new index from all files.")
        all_documents = []
        for file_path in file_paths:
            if os.path.exists(file_path):
                docs = load_document(file_path)
                if docs:
                    all_documents.extend(chunk_document(docs))
        
        if all_documents:
            db = FAISS.from_documents(all_documents, embeddings)
            db.save_local(unit_index_path)
    
    return db

# Query the RAG system
def query_rag(unit, query_text):
    """Query the RAG system for a specific unit."""
    db = get_unit_faiss_db(unit)
    if db is None:
        return "I couldn't access the knowledge base for this unit. Please make sure there are documents uploaded."
    
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        return "Error: GROQ_API_KEY environment variable not set. Please set it to your Groq API key."
    
    try:
        llm = ChatGroq(
            api_key=groq_api_key,
            model_name="llama-3.3-70b-versatile",
            temperature=0.7
        )
        chain = RetrievalQA.from_chain_type(llm=llm, retriever=db.as_retriever())
        result = chain.run(query_text)
        return result
    except Exception as e:
        return f"An error occurred during answer generation: {str(e)}"

def generate_answer(question, unit):
    try:
        # Get embeddings
        embeddings = get_embeddings()
        if not embeddings:
            return "Error: Could not load embeddings model"

        # Load or create FAISS index
        index = get_or_create_faiss_index(unit, embeddings)
        if not index:
            return "Error: Could not load or create FAISS index"

        # Create retriever
        retriever = index.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 3}
        )

        # Create LLM
        llm = ChatGroq(
            model="llama3-70b-8192",
            temperature=0.7
        )

        # Create prompt template
        template = """You are a helpful study assistant. Use the following pieces of context to answer the question at the end.
        If you don't know the answer, just say that you don't know, don't try to make up an answer.

        Context: {context}

        Question: {question}

        Answer:"""

        prompt = ChatPromptTemplate.from_template(template)

        # Create chain
        chain = (
            {"context": retriever, "question": RunnablePassthrough()}
            | prompt
            | llm
            | StrOutputParser()
        )

        # Get response
        result = chain.invoke(question)
        return result

    except Exception as e:
        print(f"Error in RAG response: {str(e)}")
        return f"Error: {str(e)}"

