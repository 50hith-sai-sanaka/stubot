# Study Assistant - RAG-Powered Learning Platform

A comprehensive Flask-based study assistant website with a study planner, dynamic RAG-powered content generation (flashcards, mnemonics, 5th-grade explanations), and an enhanced chatbox, integrating existing RAG components and SQLite database.

## Features

- **Study Planner**: Select unit and available time to get a personalized study plan
- **Dynamic Content Generation**: Automatically generates learning materials using RAG technology
  - Flashcards for active recall
  - Mnemonics for better retention
  - 5th-grade explanations for complex topics
- **PDF Management**: Upload, view, and delete PDF study materials by unit
- **Interactive Chat**: Ask questions about specific topics with RAG-powered responses
- **Modern UI**: Clean, responsive design with a blackish-reddish theme

## Installation

1. Clone this repository or extract the zip file
2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Set up your Groq API key in the `.env` file:
   ```
   GROQ_API_KEY=your_groq_api_key_here
   ```

## Usage

1. Start the application:
   ```bash
   python app.py
   ```
2. Open your web browser and navigate to `http://localhost:5000`
3. Use the application:
   - **Home**: Create a study plan by selecting a unit and available time
   - **Upload**: Add PDF materials to specific units
   - **Manage**: View and delete PDF files by unit
   - **Subtopic Pages**: Access flashcards, mnemonics, explanations, and chat

## Project Structure

```
study_assistant/
├── app.py                 # Main Flask application
├── rag_utils.py           # RAG integration utilities
├── content_utils.py       # Content generation utilities
├── db_utils.py            # Database utilities
├── study.db               # SQLite database
├── .env                   # Environment variables (API keys)
├── requirements.txt       # Python dependencies
├── static/                # Static assets
│   ├── css/               # CSS stylesheets
│   ├── js/                # JavaScript files
│   └── uploads/           # Uploaded PDF files
└── templates/             # HTML templates
    ├── base.html          # Base template
    ├── home.html          # Home page
    ├── subtopic.html      # Subtopic content page
    ├── upload.html        # Upload page
    └── manage.html        # Manage files page
```

## Troubleshooting

- **Missing PDF Files**: Ensure PDFs are uploaded to the correct unit
- **RAG Not Working**: Check your Groq API key in the `.env` file
- **Slow Content Generation**: The first time accessing a subtopic may take longer as embeddings are generated
- **Database Issues**: If you encounter database problems, try deleting `study.db` and restarting the application to recreate it

## Dependencies

- Flask: Web framework
- Langchain: RAG framework
- FAISS: Vector database for embeddings
- Groq: LLM provider
- HuggingFace: Embeddings model
- SQLite: Database

## License

This project is for educational purposes only.

## Acknowledgements

- Groq for providing the LLM API
- Langchain for the RAG framework
- HuggingFace for the embeddings model

