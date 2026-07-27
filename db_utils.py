import os
import sqlite3
import json
from typing import Dict, List, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database functions
def get_db():
    """Get a connection to the SQLite database."""
    return sqlite3.connect('study.db')

def init_db():
    """Initialize the database with required tables."""
    conn = get_db()
    cur = conn.cursor()
    
    # Create materials table if not exists
    cur.execute('''
        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit TEXT NOT NULL,
            file_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create topics table if not exists
    cur.execute('''
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unit TEXT NOT NULL,
            name TEXT NOT NULL,
            UNIQUE(unit, name)
        )
    ''')
    
    # Create subtopics table if not exists
    cur.execute('''
        CREATE TABLE IF NOT EXISTS subtopics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            time_estimate INTEGER NOT NULL,
            FOREIGN KEY (topic_id) REFERENCES topics (id),
            UNIQUE(topic_id, name)
        )
    ''')
    
    # Insert default topics and subtopics if they don't exist
    # UNIT 1: Introduction to Software Engineering
    insert_default_topic_data(cur, 'unit1', {
        'Introduction to Software Engineering': [
            {'name': 'Evolution of software development', 'time': 20},
            {'name': 'Software development projects', 'time': 20},
            {'name': 'Exploratory style of software development', 'time': 20},
            {'name': 'Emergence of software engineering', 'time': 20},
            {'name': 'Notable changes in software development practices', 'time': 22},
            {'name': 'Computer system engineering', 'time': 25}
        ],
        'Software Life Cycle Models': [
            {'name': 'Basic concepts', 'time': 20},
            {'name': 'Waterfall model and its extensions', 'time': 25},
            {'name': 'Rapid application development', 'time': 20},
            {'name': 'Agile development model', 'time': 25},
            {'name': 'Spiral model', 'time': 22}
        ],
        'Agility': [
            {'name': 'Agility and the Cost of Change', 'time': 20},
            {'name': 'Agile Process', 'time': 22},
            {'name': 'Extreme Programming (XP)', 'time': 25},
            {'name': 'Other Agile Process Models', 'time': 20},
            {'name': 'Tool Set for the Agile Process (Text Book 2)', 'time': 20}
        ]
    })
    
    # UNIT 2: Software Project Management & Requirements
    insert_default_topic_data(cur, 'unit2', {
        'Software Project Management': [
            {'name': 'Software project management complexities', 'time': 22},
            {'name': 'Responsibilities of a software project manager', 'time': 20},
            {'name': 'Metrics for project size estimation', 'time': 20},
            {'name': 'Project estimation techniques', 'time': 22},
            {'name': 'Empirical Estimation techniques', 'time': 25},
            {'name': 'COCOMO, Halstead\'s software science', 'time': 28},
            {'name': 'Risk management', 'time': 22}
        ],
        'Requirements Analysis and Specification': [
            {'name': 'Requirements gathering and analysis', 'time': 25},
            {'name': 'Software Requirements Specification (SRS)', 'time': 22},
            {'name': 'Formal system specification', 'time': 25},
            {'name': 'Axiomatic specification', 'time': 20},
            {'name': 'Algebraic specification', 'time': 20},
            {'name': 'Executable specification and 4GL', 'time': 22}
        ]
    })
    
    # UNIT 3: Software Design & Testing
    insert_default_topic_data(cur, 'unit3', {
        'Software Design': [
            {'name': 'Design process overview', 'time': 20},
            {'name': 'Characteristics of good design', 'time': 20},
            {'name': 'Layered module design', 'time': 22},
            {'name': 'Cohesion and Coupling', 'time': 25},
            {'name': 'Approaches to software design', 'time': 22}
        ],
        'Function-Oriented Design': [
            {'name': 'SA/SD methodology', 'time': 20},
            {'name': 'Structured analysis', 'time': 22},
            {'name': 'DFD model of a system', 'time': 25},
            {'name': 'Structured & detailed design', 'time': 22},
            {'name': 'Design review', 'time': 20}
        ],
        'User Interface Design': [
            {'name': 'Characteristics of good UI', 'time': 20},
            {'name': 'Types of user interfaces', 'time': 20},
            {'name': 'GUI development basics', 'time': 22},
            {'name': 'UI design methodology', 'time': 25}
        ],
        'Coding and Testing': [
            {'name': 'Code review, documentation', 'time': 20},
            {'name': 'Black-box & White-box testing', 'time': 25},
            {'name': 'Debugging, program analysis tools', 'time': 22},
            {'name': 'Integration testing', 'time': 20},
            {'name': 'Testing object-oriented programs', 'time': 22},
            {'name': 'Smoke testing', 'time': 20}
        ]
    })
    
    # UNIT 4: Quality, CASE Tools, Maintenance
    insert_default_topic_data(cur, 'unit4', {
        'Software Quality & Standards': [
            {'name': 'Software reliability & statistical testing', 'time': 25},
            {'name': 'Software quality & ISO 9000', 'time': 22},
            {'name': 'SEI Capability Maturity Model', 'time': 22},
            {'name': 'Six Sigma & other standards', 'time': 22}
        ],
        'CASE Tools': [
            {'name': 'Scope of CASE', 'time': 20},
            {'name': 'CASE environment', 'time': 20},
            {'name': 'Lifecycle support', 'time': 22},
            {'name': 'Second-gen CASE tools', 'time': 20}
        ],
        'Software Maintenance & Reuse': [
            {'name': 'Characteristics of software maintenance', 'time': 20},
            {'name': 'Reverse engineering', 'time': 22},
            {'name': 'Maintenance models', 'time': 22},
            {'name': 'Maintenance cost estimation', 'time': 25},
            {'name': 'What is reuse?', 'time': 20},
            {'name': 'Barriers to reuse', 'time': 22},
            {'name': 'Reuse approach', 'time': 22},
            {'name': 'Organizational reuse strategy', 'time': 25}
        ]
    })
    
    conn.commit()
    conn.close()

def insert_default_topic_data(cursor, unit: str, topics_data: Dict[str, List[Dict[str, Any]]]):
    """Insert default topics and subtopics for a unit if they don't exist."""
    for topic_name, subtopics in topics_data.items():
        # Check if topic exists
        cursor.execute("SELECT id FROM topics WHERE unit = ? AND name = ?", (unit, topic_name))
        topic_result = cursor.fetchone()
        
        if topic_result:
            topic_id = topic_result[0]
        else:
            # Insert new topic
            cursor.execute("INSERT INTO topics (unit, name) VALUES (?, ?)", (unit, topic_name))
            topic_id = cursor.lastrowid
        
        # Insert subtopics
        for subtopic in subtopics:
            cursor.execute(
                "INSERT OR IGNORE INTO subtopics (topic_id, name, time_estimate) VALUES (?, ?, ?)",
                (topic_id, subtopic['name'], subtopic['time'])
            )

def get_topics_for_unit(unit: str) -> Dict[str, List[Dict[str, Any]]]:
    """Get all topics and subtopics for a specific unit."""
    conn = get_db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    
    # Get all topics for the unit
    cur.execute("""
        SELECT t.id, t.name 
        FROM topics t 
        WHERE t.unit = ?
        ORDER BY t.id
    """, (unit,))
    
    topics = cur.fetchall()
    result = {}
    
    for topic in topics:
        # Get subtopics for each topic
        cur.execute("""
            SELECT s.id, s.name, s.time_estimate 
            FROM subtopics s 
            WHERE s.topic_id = ?
            ORDER BY s.id
        """, (topic['id'],))
        
        subtopics = cur.fetchall()
        result[topic['name']] = [
            {'id': s['id'], 'name': s['name'], 'time': s['time_estimate']} 
            for s in subtopics
        ]
    
    conn.close()
    return result

def get_files_for_unit(unit: str) -> List[Dict[str, Any]]:
    """Get all files for a specific unit."""
    conn = get_db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    
    cur.execute("""
        SELECT id, file_name, file_path, upload_date 
        FROM materials 
        WHERE unit = ?
        ORDER BY upload_date DESC
    """, (unit,))
    
    files = cur.fetchall()
    conn.close()
    
    return [dict(f) for f in files]

def get_subtopic_details(unit: str, subtopic_name: str) -> Dict[str, Any]:
    """Get details for a specific subtopic."""
    conn = get_db()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    
    # Get subtopic details
    cur.execute("""
        SELECT s.id, s.name, s.time_estimate, t.name as topic_name
        FROM subtopics s
        JOIN topics t ON s.topic_id = t.id
        WHERE t.unit = ? AND s.name = ?
    """, (unit, subtopic_name))
    
    subtopic = cur.fetchone()
    conn.close()
    
    if not subtopic:
        return None
    
    return dict(subtopic)

# Cache for RAG-generated content
RAG_CACHE = {}

def get_cached_content(unit: str, subtopic: str, content_type: str) -> str:
    """Get cached RAG-generated content if available."""
    cache_key = f"{unit}_{subtopic}_{content_type}"
    return RAG_CACHE.get(cache_key)

def set_cached_content(unit: str, subtopic: str, content_type: str, content: str):
    """Cache RAG-generated content."""
    cache_key = f"{unit}_{subtopic}_{content_type}"
    RAG_CACHE[cache_key] = content

