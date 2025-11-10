# db.py - sets up the database engine and a helper to create tables

from sqlmodel import SQLModel, create_engine, Session  # import SQLModel, engine and session classes
import os  # for reading environment variables if needed

# Use SQLite file database stored in local file 'mentara.db' for simplicity
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///mentara.db")  # DB URL from env or default

# Create the SQLAlchemy engine which SQLModel wraps; echo=False to avoid verbose SQL logs
engine = create_engine(DATABASE_URL, echo=False, connect_args={"check_same_thread": False})

def create_db_and_tables():
    """
    Create database tables based on SQLModel models.
    Call this at app startup to ensure tables exist.
    """
    SQLModel.metadata.create_all(engine)  # create all tables defined by SQLModel subclasses

def get_session():
    """
    Provide a new Session object. Use with 'with' to ensure it's closed.
    """
    return Session(engine)  # return a SQLModel Session instance connected to the engine