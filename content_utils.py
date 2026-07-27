import os
import markdown
from typing import Dict, List, Any
from rag_utils import query_rag

# Constants for RAG prompts
FLASHCARD_PROMPT = """
Generate 10 flashcards to help understand the subtopic: {subtopic_name}. 
Each flashcard should have a question on the front and the answer on the back.
Format your response as a JSON array of objects with 'front' and 'back' properties.
Example:
[
  {{"front": "What is a variable?", "back": "A named storage location in memory that holds a value."}},
  {{"front": "What is a function?", "back": "A reusable block of code that performs a specific task."}}
]
"""

MNEMONIC_PROMPT = """
Generate 3-5 easy-to-remember mnemonics or memory aids to help recall key concepts related to: {subtopic_name}.
For each mnemonic, explain what it helps remember and how to use it.
Format your response in markdown with clear headings and bullet points.
"""

EXPLANATION_PROMPT = """
Explain the subtopic "{subtopic_name}" in a way that a 5th grader (10-11 years old) can understand.
Use simple language, analogies, and examples that children can relate to.
Avoid complex terminology, and if you must use technical terms, explain them in simple words.
Format your response in markdown with clear headings, bullet points, and short paragraphs.
"""

CHAT_PROMPT = """
The user is asking about the subtopic "{subtopic_name}" with the following question:
"{query}"

Provide a helpful, accurate, and concise answer based on the content in the provided documents.
If the documents don't contain relevant information to answer the question, acknowledge this and provide general information about the topic if possible.
"""

def parse_flashcards(content: str) -> List[Dict[str, str]]:
    """Parse flashcards from RAG response."""
    import json
    try:
        # Find JSON array in the content
        start_idx = content.find('[')
        end_idx = content.rfind(']') + 1
        
        if start_idx >= 0 and end_idx > start_idx:
            json_str = content[start_idx:end_idx]
            flashcards = json.loads(json_str)
            return flashcards
        else:
            # Fallback: Create a simple flashcard from the content
            return [{"front": "Key Concept", "back": content}]
    except json.JSONDecodeError:
        # Fallback: Create a simple flashcard from the content
        return [{"front": "Key Concept", "back": content}]

def generate_content(unit: str, subtopic: str, content_type: str) -> str:
    """Generate content using RAG based on content type."""
    if content_type == "flashcards":
        prompt = FLASHCARD_PROMPT.format(subtopic_name=subtopic)
    elif content_type == "mnemonics":
        prompt = MNEMONIC_PROMPT.format(subtopic_name=subtopic)
    elif content_type == "explanation":
        prompt = EXPLANATION_PROMPT.format(subtopic_name=subtopic)
    else:
        return "Invalid content type"
    
    # Query RAG system
    response = query_rag(unit, prompt)
    
    # Process response based on content type
    if content_type == "flashcards":
        return parse_flashcards(response)
    else:
        # Convert markdown to HTML for other content types
        return markdown.markdown(response)

def process_chat_query(unit: str, subtopic: str, query: str) -> str:
    """Process a chat query using RAG."""
    prompt = CHAT_PROMPT.format(subtopic_name=subtopic, query=query)
    response = query_rag(unit, prompt)
    return response

