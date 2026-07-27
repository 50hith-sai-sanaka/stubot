from flask import Flask, render_template, request, redirect, url_for, send_from_directory, session, jsonify, flash
import os
import sqlite3
from werkzeug.utils import secure_filename
import datetime
from dotenv import load_dotenv
import hashlib
import json
import threading
import time

# Import utility modules
from db_utils import init_db, get_topics_for_unit, get_files_for_unit, get_subtopic_details
from db_utils import get_cached_content, set_cached_content
from content_utils import generate_content, process_chat_query
from rag_utils import query_rag, get_unit_faiss_db

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)  # For session management

# Configuration
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'pdf'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload size
FAISS_INDEX_PATH = "static/faiss_index"
PROCESSED_FILES_CACHE = "static/processed_files_cache.json"

# Create necessary directories
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(FAISS_INDEX_PATH, exist_ok=True)

# Initialize database
init_db()

def get_db():
    return sqlite3.connect('study.db')

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Home page - Study planner
@app.route('/', methods=['GET', 'POST'])
def home():
    units = ['unit1', 'unit2', 'unit3', 'unit4']
    selected_unit = None
    topics = {}
    time_value = None
    time_unit = None
    
    if request.method == 'POST':
        selected_unit = request.form.get('unit')
        time_value = request.form.get('time')
        time_unit = request.form.get('time_unit')
        
        if selected_unit:
            topics = get_topics_for_unit(selected_unit)
    
    return render_template('home.html', 
                          selected_unit=selected_unit, 
                          topics=topics, 
                          units=units,
                          time_value=time_value,
                          time_unit=time_unit)

# Subtopic page - Content display
@app.route('/subtopic/<unit>/<subtopic>', methods=['GET'])
def subtopic(unit, subtopic):
    # Get subtopic details
    subtopic_details = get_subtopic_details(unit, subtopic)
    if not subtopic_details:
        flash('Subtopic not found', 'error')
        return redirect(url_for('home'))
    
    # Get files for the unit
    files = get_files_for_unit(unit)
    
    # Get cached content or generate in background
    flashcards = get_cached_content(unit, subtopic, 'flashcards')
    mnemonics = get_cached_content(unit, subtopic, 'mnemonics')
    explanation = get_cached_content(unit, subtopic, 'explanation')
    
    # Start background content generation if not cached
    if not flashcards or not mnemonics or not explanation:
        threading.Thread(target=background_content_generation, 
                        args=(unit, subtopic)).start()
    
    # Get chat messages from session
    messages = session.get(f'chat_{unit}_{subtopic}', [])
    
    return render_template('subtopic.html',
                          unit=unit,
                          subtopic_name=subtopic,
                          time_estimate=subtopic_details['time_estimate'],
                          files=files,
                          flashcards=flashcards,
                          mnemonics=mnemonics,
                          explanation=explanation,
                          messages=messages)

# Background content generation
def background_content_generation(unit, subtopic):
    """Generate content in background to avoid blocking the UI."""
    # Generate flashcards if not cached
    if not get_cached_content(unit, subtopic, 'flashcards'):
        flashcards = generate_content(unit, subtopic, 'flashcards')
        set_cached_content(unit, subtopic, 'flashcards', flashcards)
    
    # Generate mnemonics if not cached
    if not get_cached_content(unit, subtopic, 'mnemonics'):
        mnemonics = generate_content(unit, subtopic, 'mnemonics')
        set_cached_content(unit, subtopic, 'mnemonics', mnemonics)
    
    # Generate explanation if not cached
    if not get_cached_content(unit, subtopic, 'explanation'):
        explanation = generate_content(unit, subtopic, 'explanation')
        set_cached_content(unit, subtopic, 'explanation', explanation)

# Subtopic chat endpoint
@app.route('/subtopic/chat', methods=['POST'])
def subtopic_chat():
    if request.method == 'POST':
        query = request.form.get('query')
        unit = request.form.get('unit')
        subtopic = request.form.get('subtopic')
        
        if not query or not unit or not subtopic:
            return redirect(url_for('subtopic', unit=unit, subtopic=subtopic))
        
        # Get chat messages from session
        chat_key = f'chat_{unit}_{subtopic}'
        if chat_key not in session:
            session[chat_key] = []
        
        messages = session[chat_key]
        
        # Add user message
        messages.append({"role": "user", "content": query})
        
        # Process query
        try:
            response = process_chat_query(unit, subtopic, query)
            messages.append({"role": "assistant", "content": response})
        except Exception as e:
            messages.append({"role": "assistant", "content": f"Error: {str(e)}"})
        
        # Update session
        session[chat_key] = messages
        
        return redirect(url_for('subtopic', unit=unit, subtopic=subtopic))

# Upload page - Upload PDFs for a specific unit
@app.route('/upload', methods=['GET', 'POST'])
def upload():
    units = ['unit1', 'unit2', 'unit3', 'unit4']
    success = None
    error = None
    
    if request.method == 'POST':
        unit = request.form.get('unit')
        file = request.files.get('file')
        
        if not unit or not file:
            error = "Please select a unit and a file"
        elif file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            unit_folder = os.path.join(app.config['UPLOAD_FOLDER'], unit)
            
            # Ensure unit folder exists
            if not os.path.exists(unit_folder):
                os.makedirs(unit_folder)
            
            # Save file to unit folder
            file_path = os.path.join(unit_folder, filename)
            file.save(file_path)
            
            # Save file info to database
            relative_path = f'/static/uploads/{unit}/{filename}'
            conn = get_db()
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO materials (unit, file_name, file_path) VALUES (?, ?, ?)",
                (unit, filename, relative_path)
            )
            conn.commit()
            conn.close()
            
            # Clear the processed files cache to force reprocessing
            if os.path.exists(PROCESSED_FILES_CACHE):
                os.remove(PROCESSED_FILES_CACHE)
            
            success = f"File '{filename}' uploaded successfully to {unit}"
        else:
            error = "Only PDF files are allowed"
    
    return render_template('upload.html', units=units, success=success, error=error)

# Manage page - View and delete files
@app.route('/manage', methods=['GET', 'POST'])
def manage():
    units = ['unit1', 'unit2', 'unit3', 'unit4']
    selected_unit = None
    files = []
    success = request.args.get('success')
    error = request.args.get('error')
    
    if request.method == 'POST':
        selected_unit = request.form.get('unit')
    else:
        selected_unit = request.args.get('unit')
    
    if selected_unit:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT id, file_name, unit, file_path, upload_date FROM materials WHERE unit=?", (selected_unit,))
        files = cur.fetchall()
        conn.close()
    
    return render_template('manage.html', selected_unit=selected_unit, files=files, 
                          units=units, success=success, error=error)

# Delete file endpoint
@app.route('/delete_file', methods=['POST'])
def delete_file():
    if request.method == 'POST':
        file_id = request.form.get('file_id')
        unit = request.form.get('unit')
        
        if not file_id:
            return redirect(url_for('manage', error="File ID is required"))
        
        try:
            # Get file info before deletion
            conn = get_db()
            cur = conn.cursor()
            cur.execute("SELECT file_path, file_name FROM materials WHERE id=?", (file_id,))
            file_info = cur.fetchone()
            
            if not file_info:
                conn.close()
                return redirect(url_for('manage', error="File not found"))
            
            file_path = file_info[0]
            file_name = file_info[1]
            
            # Remove leading slash if present
            if file_path.startswith('/'):
                file_path = file_path[1:]
            
            # Get absolute path
            abs_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), file_path)
            
            # Delete file from filesystem if it exists
            if os.path.exists(abs_file_path):
                os.remove(abs_file_path)
            
            # Delete entry from database
            cur.execute("DELETE FROM materials WHERE id=?", (file_id,))
            conn.commit()
            conn.close()
            
            # Clear the processed files cache to force reprocessing
            cache_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), PROCESSED_FILES_CACHE)
            if os.path.exists(cache_path):
                os.remove(cache_path)
            
            # Clear the FAISS index for the unit
            unit_index_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), FAISS_INDEX_PATH, unit)
            if os.path.exists(unit_index_path):
                import shutil
                shutil.rmtree(unit_index_path)
            
            return redirect(url_for('manage', unit=unit, success=f"File '{file_name}' deleted successfully"))
            
        except Exception as e:
            return redirect(url_for('manage', unit=unit, error=f"Error deleting file: {str(e)}"))
    
    return redirect(url_for('manage'))

# Serve uploaded files
@app.route('/static/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# API endpoint to check content generation status
@app.route('/api/content_status', methods=['GET'])
def content_status():
    unit = request.args.get('unit')
    subtopic = request.args.get('subtopic')
    
    if not unit or not subtopic:
        return jsonify({"error": "Unit and subtopic are required"}), 400
    
    # Check if content is generated
    flashcards = get_cached_content(unit, subtopic, 'flashcards')
    mnemonics = get_cached_content(unit, subtopic, 'mnemonics')
    explanation = get_cached_content(unit, subtopic, 'explanation')
    
    return jsonify({
        "flashcards": flashcards is not None,
        "mnemonics": mnemonics is not None,
        "explanation": explanation is not None
    })

# API endpoint to get generated content
@app.route('/api/content', methods=['GET'])
def get_content():
    unit = request.args.get('unit')
    subtopic = request.args.get('subtopic')
    content_type = request.args.get('type')
    
    if not unit or not subtopic or not content_type:
        return jsonify({"error": "Unit, subtopic, and type are required"}), 400
    
    # Get content
    content = get_cached_content(unit, subtopic, content_type)
    
    if content is None:
        return jsonify({"error": "Content not generated yet"}), 404
    
    return jsonify({"content": content})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

