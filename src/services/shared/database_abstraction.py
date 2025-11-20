"""
Database abstraction layer - supports both PostgreSQL and SQLite
Automatically detects which database is configured and uses it
"""
import os
import logging
from typing import Optional, Any, Dict, List
from enum import Enum
import sqlite3
from contextlib import asynccontextmanager

logger = logging.getLogger(__name__)


class DatabaseBackend(Enum):
    """Available database backends"""
    POSTGRESQL = "postgresql"
    SQLITE = "sqlite"


def detect_database_backend() -> DatabaseBackend:
    """
    Detect which database backend is configured
    
    Priority:
    1. POSTGRESQL if POSTGRES_CONNECTION_STRING is set
    2. SQLITE if SQLITE_DB_PATH is set or as fallback
    
    Returns:
        DatabaseBackend enum value
    """
    if os.getenv("POSTGRES_CONNECTION_STRING") or os.getenv("DATABASE_URL"):
        logger.info("Using PostgreSQL database backend")
        return DatabaseBackend.POSTGRESQL
    else:
        logger.info("Using SQLite database backend (low-cost mode)")
        return DatabaseBackend.SQLITE


class DatabaseConnection:
    """
    Unified database connection interface
    Automatically uses PostgreSQL or SQLite based on configuration
    """
    
    def __init__(self):
        """Initialize database connection"""
        self.backend = detect_database_backend()
        self._connection = None
        self._pool = None
        
    async def connect(self):
        """Connect to the database"""
        if self.backend == DatabaseBackend.POSTGRESQL:
            await self._connect_postgresql()
        else:  # SQLITE
            await self._connect_sqlite()
            
        logger.info(f"Connected to {self.backend.value} database")
        
    async def _connect_postgresql(self):
        """Connect to PostgreSQL using asyncpg"""
        try:
            import asyncpg
            
            conn_str = os.getenv("POSTGRES_CONNECTION_STRING") or os.getenv("DATABASE_URL")
            if not conn_str:
                raise ValueError("PostgreSQL connection string not found")
                
            # Create connection pool
            self._pool = await asyncpg.create_pool(
                conn_str,
                min_size=1,
                max_size=10,
                command_timeout=60
            )
            
            logger.info("Connected to PostgreSQL")
            
        except ImportError:
            raise ImportError(
                "asyncpg is required for PostgreSQL support. "
                "Install it with: pip install asyncpg"
            )
            
    async def _connect_sqlite(self):
        """Connect to SQLite"""
        import aiosqlite
        
        # Get database path from environment or use default
        db_path = os.getenv("SQLITE_DB_PATH", "/mnt/data/realestate.db")
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        
        # Connect to SQLite
        self._connection = await aiosqlite.connect(db_path)
        
        # Enable foreign keys
        await self._connection.execute("PRAGMA foreign_keys = ON")
        
        # Enable WAL mode for better concurrency
        await self._connection.execute("PRAGMA journal_mode = WAL")
        
        logger.info(f"Connected to SQLite at {db_path}")
        
    async def execute(self, query: str, *args) -> Any:
        """
        Execute a query
        
        Args:
            query: SQL query
            *args: Query parameters
            
        Returns:
            Query result
        """
        if self.backend == DatabaseBackend.POSTGRESQL:
            async with self._pool.acquire() as conn:
                return await conn.execute(query, *args)
        else:  # SQLITE
            cursor = await self._connection.execute(query, args)
            await self._connection.commit()
            return cursor
            
    async def fetch(self, query: str, *args) -> List[Dict[str, Any]]:
        """
        Fetch multiple rows
        
        Args:
            query: SQL query
            *args: Query parameters
            
        Returns:
            List of rows as dictionaries
        """
        if self.backend == DatabaseBackend.POSTGRESQL:
            async with self._pool.acquire() as conn:
                rows = await conn.fetch(query, *args)
                return [dict(row) for row in rows]
        else:  # SQLITE
            cursor = await self._connection.execute(query, args)
            rows = await cursor.fetchall()
            
            # Get column names
            columns = [description[0] for description in cursor.description]
            
            # Convert to dictionaries
            return [dict(zip(columns, row)) for row in rows]
            
    async def fetchrow(self, query: str, *args) -> Optional[Dict[str, Any]]:
        """
        Fetch a single row
        
        Args:
            query: SQL query
            *args: Query parameters
            
        Returns:
            Row as dictionary or None
        """
        if self.backend == DatabaseBackend.POSTGRESQL:
            async with self._pool.acquire() as conn:
                row = await conn.fetchrow(query, *args)
                return dict(row) if row else None
        else:  # SQLITE
            cursor = await self._connection.execute(query, args)
            row = await cursor.fetchone()
            
            if not row:
                return None
                
            # Get column names
            columns = [description[0] for description in cursor.description]
            
            # Convert to dictionary
            return dict(zip(columns, row))
            
    async def fetchval(self, query: str, *args) -> Any:
        """
        Fetch a single value
        
        Args:
            query: SQL query
            *args: Query parameters
            
        Returns:
            Single value
        """
        if self.backend == DatabaseBackend.POSTGRESQL:
            async with self._pool.acquire() as conn:
                return await conn.fetchval(query, *args)
        else:  # SQLITE
            cursor = await self._connection.execute(query, args)
            row = await cursor.fetchone()
            return row[0] if row else None
            
    async def close(self):
        """Close the database connection"""
        if self.backend == DatabaseBackend.POSTGRESQL:
            if self._pool:
                await self._pool.close()
                self._pool = None
        else:  # SQLITE
            if self._connection:
                await self._connection.close()
                self._connection = None
                
        logger.info(f"Closed {self.backend.value} database connection")
        
    @asynccontextmanager
    async def transaction(self):
        """
        Context manager for database transactions
        
        Usage:
            async with db.transaction():
                await db.execute("INSERT ...")
                await db.execute("UPDATE ...")
        """
        if self.backend == DatabaseBackend.POSTGRESQL:
            async with self._pool.acquire() as conn:
                async with conn.transaction():
                    yield conn
        else:  # SQLITE
            try:
                yield self._connection
                await self._connection.commit()
            except Exception:
                await self._connection.rollback()
                raise


# Convenience function
async def create_connection() -> DatabaseConnection:
    """
    Create and connect to the database
    
    Returns:
        Connected database connection
    """
    db = DatabaseConnection()
    await db.connect()
    return db


# Migration helper for SQLite
async def initialize_sqlite_schema(db: DatabaseConnection):
    """
    Initialize SQLite database schema
    
    Args:
        db: Database connection
    """
    if db.backend != DatabaseBackend.SQLITE:
        logger.warning("initialize_sqlite_schema called on non-SQLite database")
        return
        
    logger.info("Initializing SQLite schema")
    
    # Create tables
    await db.execute("""
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            source TEXT NOT NULL,
            title TEXT,
            price_ils REAL,
            address TEXT,
            city TEXT,
            size_sqm REAL,
            rooms INTEGER,
            floor INTEGER,
            year_built INTEGER,
            coordinates_lat REAL,
            coordinates_lon REAL,
            scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            enriched_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    await db.execute("""
        CREATE TABLE IF NOT EXISTS valuations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER NOT NULL,
            current_value_ils REAL,
            predicted_10y_value_ils REAL,
            predicted_10y_increase_percent REAL,
            estimated_monthly_rent_ils REAL,
            annual_rental_yield_percent REAL,
            investment_score TEXT,
            confidence_score REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (property_id) REFERENCES properties(id)
        )
    """)
    
    # Create indexes
    await db.execute("CREATE INDEX IF NOT EXISTS idx_properties_url ON properties(url)")
    await db.execute("CREATE INDEX IF NOT EXISTS idx_properties_city ON properties(city)")
    await db.execute("CREATE INDEX IF NOT EXISTS idx_valuations_property_id ON valuations(property_id)")
    
    logger.info("SQLite schema initialized successfully")
