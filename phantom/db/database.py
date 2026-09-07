"""Database connection and session management for Phantom."""

import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
from contextlib import contextmanager
from typing import Generator

from shared.config import get_config
from .models import Base

logger = logging.getLogger(__name__)

# Global variables
_engine = None
_SessionLocal = None


def get_database_url() -> str:
    """Get database URL from configuration.
    
    Returns:
        Database URL string
    """
    config = get_config()
    pg_config = config.get_section("postgresql")
    
    host = pg_config.get("host", "localhost")
    port = pg_config.get("port", 5432)
    database = pg_config.get("database", "genai_poc")
    user = pg_config.get("user", "postgres")
    password = pg_config.get("password", "postgres")
    
    # Try to get from environment variables first
    import os
    host = os.getenv("POSTGRES_HOST", host)
    port = os.getenv("POSTGRES_PORT", str(port))
    database = os.getenv("POSTGRES_DATABASE", database)
    user = os.getenv("POSTGRES_USER", user)
    password = os.getenv("POSTGRES_PASSWORD", password)
    
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


def init_database():
    """Initialize database connection and create tables.
    
    This function creates the database engine and session factory,
    and creates all tables if they don't exist.
    """
    global _engine, _SessionLocal
    
    try:
        database_url = get_database_url()
        
        # Create engine
        _engine = create_engine(
            database_url,
            poolclass=NullPool,  # Use NullPool for simplicity
            echo=False  # Set to True for SQL query logging
        )
        
        # Create session factory
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
        
        # Create all tables
        Base.metadata.create_all(bind=_engine)
        
        logger.info("Database initialized successfully")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        raise


def get_session() -> Session:
    """Get database session.
    
    Returns:
        SQLAlchemy session
        
    Raises:
        RuntimeError: If database is not initialized
    """
    global _SessionLocal
    
    if _SessionLocal is None:
        init_database()
    
    return _SessionLocal()


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """Get database session as context manager.
    
    Yields:
        SQLAlchemy session
        
    Example:
        with get_db_session() as session:
            alert = session.query(Alert).filter(Alert.id == 1).first()
    """
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def close_database():
    """Close database connection."""
    global _engine
    
    if _engine:
        _engine.dispose()
        logger.info("Database connection closed")









