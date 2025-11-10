```markdown
# Mentara AI - Python Starter (FastAPI)

This is a starter project scaffold for Mentara AI — an educational assistant for students and teachers.
It provides a Chat-like UI, role-based dashboards (student/teacher), file upload for e-books, and translation
(English / Amharic / French) powered by your OpenAI API key and GPT-5-mini.

## Features included
- FastAPI backend with Jinja2 templates
- SQLite (SQLModel) for Users and E-book metadata
- Simple session-based authentication (teacher/student roles)
- Chat endpoint that forwards user messages to OpenAI (model configurable)
- Translation endpoint (English, Amharic, French)
- File upload for E-books saved to `uploads/`
- Clear inline comments in Python files to help you learn

## Requirements
- Python 3.11+
- An OpenAI API key with access to GPT-5-mini
- Install dependencies:
  pip install -r requirements.txt

## Environment variables
Create a `.env` file or export environment variables:

OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-5-mini
SECRET_KEY=a_long_random_secret_for_sessions

## Run locally
1. Create uploads dir:
   mkdir uploads

2. Initialize DB and run:
   uvicorn main:app --reload --port 8000

3. Open http://localhost:8000

## Notes
- This is an educational scaffold. For production:
  - Use a proper DB (Postgres) instead of SQLite.
  - Use HTTPS and secure cookie settings.
  - Use a cloud file store (S3) for uploads.
  - Add stricter validation and moderation (for psychological assistant).
```