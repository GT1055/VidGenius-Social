"""
VidGenius Social - Database Configuration
"""
import os
import asyncio
from typing import AsyncGenerator
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy.pool import NullPool
import structlog

from .config import settings

logger = structlog.get_logger(__name__)


class Base(DeclarativeBase):
    """Base class for all database models"""
    pass


# Database engines
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    echo=settings.DEBUG,
)

async_engine = create_async_engine(
    settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://"),
    pool_pre_ping=True,
    pool_recycle=300,
    echo=settings.DEBUG,
    poolclass=NullPool,  # Use NullPool for better connection handling
)

# Session makers
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


def create_database_if_not_exists():
    """Create the vidgenius_social database if it doesn't exist"""
    try:
        # Connect to postgres database first
        postgres_url = settings.DATABASE_URL.replace('/vidgenius_social', '/postgres')
        temp_engine = create_engine(postgres_url, isolation_level='AUTOCOMMIT')
        
        with temp_engine.connect() as conn:
            # Check if vidgenius_social database exists
            result = conn.execute(text("SELECT datname FROM pg_database WHERE datname = 'vidgenius_social'"))
            if not result.fetchone():
                logger.info("Creating vidgenius_social database...")
                conn.execute(text("CREATE DATABASE vidgenius_social"))
                logger.info("Database 'vidgenius_social' created successfully!")
            else:
                logger.info("Database 'vidgenius_social' already exists")
        
        temp_engine.dispose()
        
    except Exception as e:
        logger.error(f"Error creating database: {e}")
        # Continue anyway, maybe the database exists


async def create_tables():
    """Create all database tables"""
    try:
        create_database_if_not_exists()
        
        logger.info("Creating database tables...")
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables created successfully!")
        
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        raise


def get_db():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency to get async database session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def close_db_connections():
    """Close all database connections"""
    await async_engine.dispose()
    engine.dispose()