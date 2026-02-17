"""Database configuration for accounting service."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

# Use SQLite for local testing
DATABASE_URL = "sqlite:///./accounting_service.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables."""
    from app.models import Base
    Base.metadata.create_all(bind=engine)


# Re-export Base for compatibility
from app.models import Base

__all__ = ["engine", "SessionLocal", "get_db", "init_db", "Base"]
