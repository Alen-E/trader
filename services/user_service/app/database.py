"""Database configuration."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings

# PostgreSQL engine configuration with connection pooling
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,  # Test connections before using them
    pool_size=10,        # Number of connections to keep in the pool
    max_overflow=20,     # Maximum overflow connections beyond pool_size
    echo=False
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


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
