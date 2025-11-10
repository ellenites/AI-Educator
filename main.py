# main.py - FastAPI app with routes, authentication, role-based UI, chat & translation endpoints
# Run with: uvicorn main:app --reload

import os
import shutil
from pathlib import Path
from typing import Optional, AsyncGenerator

from fastapi import FastAPI, Request, Form, UploadFile, File, HTTPException, Depends
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from passlib.context import CryptContext
from sqlmodel import select
from dotenv import load_dotenv

from db import create_db_and_tables, get_session
from models import User, Ebook
from utils.openai_client import stream_chat_completion, translate_text

# Load environment variables from .env file
load_dotenv()

# create the FastAPI app instance
app = FastAPI()

# Mount static directory for JS/CSS
app.mount("/static", StaticFiles(directory="static"), name="static")

# Setup templates folder
templates = Jinja2Templates(directory="templates")

# Secret key for session cookie signing
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
app.add_middleware(SessionMiddleware, secret_key=SECRET_KEY)

# Create uploads dir if missing
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Password hashing context (bcrypt)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Create DB tables at startup
create_db_and_tables()

# --- Authentication Helpers ---

def get_current_user_optional(request: Request) -> Optional[User]:
    """Helper to retrieve logged-in user from session, returns None if not logged in."""
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    with get_session() as session:
        return session.get(User, user_id)

def get_current_user_required(request: Request) -> User:
    """Dependency to get the current user, raises 401 if not logged in."""
    user = get_current_user_optional(request)
    if not user:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user

# --- Utility Functions ---
def get_ebook_context(user_id: int) -> Optional[str]:
    """Fetches and extracts text from the latest uploaded ebook for a user."""
    with get_session() as session:
        statement = select(Ebook).where(Ebook.uploaded_by == user_id).order_by(Ebook.uploaded_at.desc())
        latest_ebook = session.exec(statement).first()
        if not latest_ebook:
            return None
        
        file_path = Path(latest_ebook.filename)
        if file_path.exists() and file_path.suffix == ".txt":
            return file_path.read_text(encoding='utf-8', errors='ignore')
        # TODO: Add handlers for other file types like PDF (e.g., using pypdf2)
    return None

# --- Main Routes ---

@app.get("/", response_class=HTMLResponse)
async def index(request: Request, user: Optional[User] = Depends(get_current_user_optional)):
    if user:
        return RedirectResponse(url="/dashboard")
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
async def register_get(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
async def register_post(request: Request, full_name: str = Form(...), email: str = Form(...), password: str = Form(...), role: str = Form(...)):
    if role not in ("student", "teacher"):
        raise HTTPException(status_code=400, detail="Invalid role")
    hashed = pwd_context.hash(password)
    user = User(full_name=full_name, email=email, hashed_password=hashed, role=role)
    with get_session() as session:
        session.add(user)
        session.commit()
        session.refresh(user)
    request.session["user_id"] = user.id
    return RedirectResponse(url="/dashboard", status_code=303)

@app.get("/login", response_class=HTMLResponse)
async def login_get(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login_post(request: Request, email: str = Form(...), password: str = Form(...)):
    with get_session() as session:
        user = session.exec(select(User).where(User.email == email)).first()
        if not user or not pwd_context.verify(password, user.hashed_password):
            return templates.TemplateResponse("login.html", {"request": request, "error": "Invalid credentials"})
        request.session["user_id"] = user.id
        return RedirectResponse(url="/dashboard", status_code=303)

@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request, user: User = Depends(get_current_user_required)):
    with get_session() as session:
        ebooks = session.exec(select(Ebook)).all()
    template = "dashboard_teacher.html" if user.role == "teacher" else "dashboard_student.html"
    return templates.TemplateResponse(template, {"request": request, "user": user, "ebooks": ebooks})

@app.post("/upload_ebook")
async def upload_ebook(file: UploadFile, user: User = Depends(get_current_user_required), title: Optional[str] = Form(None), description: Optional[str] = Form(None)):
    saved_path = UPLOAD_DIR / f"{user.id}_{file.filename}"
    with saved_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    ebook = Ebook(filename=str(saved_path), original_filename=file.filename, uploaded_by=user.id, title=title, description=description)
    with get_session() as session:
        session.add(ebook)
        session.commit()
    return RedirectResponse(url="/dashboard", status_code=303)

@app.get("/uploads/{file_name}")
async def serve_upload(file_name: str, user: User = Depends(get_current_user_required)):
    path = UPLOAD_DIR / file_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(path)

# --- API Endpoints ---

@app.post("/api/chat")
async def api_chat(request: Request, user: User = Depends(get_current_user_required)):
    body = await request.json()
    message = body.get("message", "")
    mode = body.get("mode", "default")
    if not message:
        return JSONResponse({"error": "Empty message"}, status_code=400)

    system_prompts = {
        "psychoassistant": " Provide supportive psychological advice but include a disclaimer: if there's risk of harm or serious mental illness, advise seeking professional help and include crisis hotline recommendation.",
        "quiz_generator": " Generate a short multiple-choice quiz with correct answer indicated and brief explanations.",
        "plan_generator": " Generate a study plan tailored to the user's input. Ask clarifying questions if needed.",
        "ebook_helper": " Use the uploaded e-book context provided. If none, ask for the relevant excerpt."
    }
    system_prompt = "You are Mentara AI, an assistant for students and teachers. Answer clearly and pedagogically."
    system_prompt += system_prompts.get(mode, "")

    messages = [{"role": "system", "content": system_prompt}]
    
    if mode == "ebook_helper":
        context = get_ebook_context(user.id)
        if context:
            messages.append({"role": "system", "content": f"E-BOOK CONTEXT:\n---\n{context}\n---"})
        else:
            messages.append({"role": "system", "content": "No e-book context found. Ask the user to upload a text file or provide the relevant passage."})

    messages.append({"role": "user", "content": message})

    async def stream_response() -> AsyncGenerator[str, None]:
        try:
            async for chunk in stream_chat_completion(messages):
                yield chunk
        except Exception as e:
            yield f"Error: {str(e)}"

    return StreamingResponse(stream_response(), media_type="text/event-stream")

@app.post("/api/translate")
async def api_translate(request: Request, user: User = Depends(get_current_user_required)):
    body = await request.json()
    text = body.get("text", "")
    target = body.get("target", "english")
    if not text:
        return JSONResponse({"error": "Empty text"}, status_code=400)
    try:
        translated = await translate_text(text, target)
        return JSONResponse({"translated": translated})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)