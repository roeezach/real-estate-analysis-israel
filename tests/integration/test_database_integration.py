"""
Integration tests for database abstraction layer
Tests both SQLite and PostgreSQL (if available)
"""
import pytest
import os
from src.services.shared.database_abstraction import (
    DatabaseConnection,
    detect_database_backend,
    DatabaseBackend,
    initialize_sqlite_schema
)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_detect_database_backend():
    """Test database backend detection"""
    backend = detect_database_backend()
    assert backend in [DatabaseBackend.POSTGRESQL, DatabaseBackend.SQLITE]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_database_connection():
    """Test database connection"""
    db = DatabaseConnection()
    await db.connect()
    
    # Initialize schema if SQLite
    if db.backend == DatabaseBackend.SQLITE:
        await initialize_sqlite_schema(db)
    
    await db.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_insert_and_fetch():
    """Test inserting and fetching data"""
    db = DatabaseConnection()
    await db.connect()
    
    if db.backend == DatabaseBackend.SQLITE:
        await initialize_sqlite_schema(db)
    
    try:
        # Insert test data
        if db.backend == DatabaseBackend.POSTGRESQL:
            await db.execute("""
                INSERT INTO properties (url, source, title, price_ils, city)
                VALUES ($1, $2, $3, $4, $5)
            """, "https://test.com/1", "Test", "Test Property", 2000000, "Tel Aviv")
        else:  # SQLite
            await db.execute("""
                INSERT INTO properties (url, source, title, price_ils, city)
                VALUES (?, ?, ?, ?, ?)
            """, "https://test.com/1", "Test", "Test Property", 2000000, "Tel Aviv")
        
        # Fetch data
        if db.backend == DatabaseBackend.POSTGRESQL:
            rows = await db.fetch("SELECT * FROM properties WHERE url = $1", "https://test.com/1")
        else:  # SQLite
            rows = await db.fetch("SELECT * FROM properties WHERE url = ?", "https://test.com/1")
        
        # Verify
        assert len(rows) == 1
        assert rows[0]["url"] == "https://test.com/1"
        assert rows[0]["title"] == "Test Property"
        assert rows[0]["price_ils"] == 2000000
        
        # Clean up
        if db.backend == DatabaseBackend.POSTGRESQL:
            await db.execute("DELETE FROM properties WHERE url = $1", "https://test.com/1")
        else:  # SQLite
            await db.execute("DELETE FROM properties WHERE url = ?", "https://test.com/1")
        
    finally:
        await db.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetchrow():
    """Test fetching single row"""
    db = DatabaseConnection()
    await db.connect()
    
    if db.backend == DatabaseBackend.SQLITE:
        await initialize_sqlite_schema(db)
    
    try:
        # Insert test data
        if db.backend == DatabaseBackend.POSTGRESQL:
            await db.execute("""
                INSERT INTO properties (url, source, title, price_ils, city)
                VALUES ($1, $2, $3, $4, $5)
            """, "https://test.com/2", "Test", "Single Row Test", 3000000, "Jerusalem")
        else:  # SQLite
            await db.execute("""
                INSERT INTO properties (url, source, title, price_ils, city)
                VALUES (?, ?, ?, ?, ?)
            """, "https://test.com/2", "Test", "Single Row Test", 3000000, "Jerusalem")
        
        # Fetch single row
        if db.backend == DatabaseBackend.POSTGRESQL:
            row = await db.fetchrow("SELECT * FROM properties WHERE url = $1", "https://test.com/2")
        else:  # SQLite
            row = await db.fetchrow("SELECT * FROM properties WHERE url = ?", "https://test.com/2")
        
        # Verify
        assert row is not None
        assert row["title"] == "Single Row Test"
        assert row["city"] == "Jerusalem"
        
        # Test non-existent row
        if db.backend == DatabaseBackend.POSTGRESQL:
            row = await db.fetchrow("SELECT * FROM properties WHERE url = $1", "https://nonexistent.com")
        else:  # SQLite
            row = await db.fetchrow("SELECT * FROM properties WHERE url = ?", "https://nonexistent.com")
        
        assert row is None
        
        # Clean up
        if db.backend == DatabaseBackend.POSTGRESQL:
            await db.execute("DELETE FROM properties WHERE url = $1", "https://test.com/2")
        else:  # SQLite
            await db.execute("DELETE FROM properties WHERE url = ?", "https://test.com/2")
        
    finally:
        await db.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_fetchval():
    """Test fetching single value"""
    db = DatabaseConnection()
    await db.connect()
    
    if db.backend == DatabaseBackend.SQLITE:
        await initialize_sqlite_schema(db)
    
    try:
        # Insert test data
        if db.backend == DatabaseBackend.POSTGRESQL:
            await db.execute("""
                INSERT INTO properties (url, source, title, price_ils, city)
                VALUES ($1, $2, $3, $4, $5)
            """, "https://test.com/3", "Test", "Value Test", 4000000, "Haifa")
        else:  # SQLite
            await db.execute("""
                INSERT INTO properties (url, source, title, price_ils, city)
                VALUES (?, ?, ?, ?, ?)
            """, "https://test.com/3", "Test", "Value Test", 4000000, "Haifa")
        
        # Fetch single value
        if db.backend == DatabaseBackend.POSTGRESQL:
            count = await db.fetchval("SELECT COUNT(*) FROM properties WHERE city = $1", "Haifa")
        else:  # SQLite
            count = await db.fetchval("SELECT COUNT(*) FROM properties WHERE city = ?", "Haifa")
        
        # Verify
        assert count >= 1
        
        # Clean up
        if db.backend == DatabaseBackend.POSTGRESQL:
            await db.execute("DELETE FROM properties WHERE url = $1", "https://test.com/3")
        else:  # SQLite
            await db.execute("DELETE FROM properties WHERE url = ?", "https://test.com/3")
        
    finally:
        await db.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_transaction():
    """Test database transactions"""
    db = DatabaseConnection()
    await db.connect()
    
    if db.backend == DatabaseBackend.SQLITE:
        await initialize_sqlite_schema(db)
    
    try:
        # Test successful transaction
        async with db.transaction():
            if db.backend == DatabaseBackend.POSTGRESQL:
                await db.execute("""
                    INSERT INTO properties (url, source, title, price_ils, city)
                    VALUES ($1, $2, $3, $4, $5)
                """, "https://test.com/4", "Test", "Transaction Test", 5000000, "Eilat")
            else:  # SQLite
                await db.execute("""
                    INSERT INTO properties (url, source, title, price_ils, city)
                    VALUES (?, ?, ?, ?, ?)
                """, "https://test.com/4", "Test", "Transaction Test", 5000000, "Eilat")
        
        # Verify committed
        if db.backend == DatabaseBackend.POSTGRESQL:
            row = await db.fetchrow("SELECT * FROM properties WHERE url = $1", "https://test.com/4")
        else:  # SQLite
            row = await db.fetchrow("SELECT * FROM properties WHERE url = ?", "https://test.com/4")
        
        assert row is not None
        assert row["title"] == "Transaction Test"
        
        # Test rollback on error
        try:
            async with db.transaction():
                if db.backend == DatabaseBackend.POSTGRESQL:
                    await db.execute("""
                        INSERT INTO properties (url, source, title, price_ils, city)
                        VALUES ($1, $2, $3, $4, $5)
                    """, "https://test.com/5", "Test", "Rollback Test", 6000000, "Netanya")
                else:  # SQLite
                    await db.execute("""
                        INSERT INTO properties (url, source, title, price_ils, city)
                        VALUES (?, ?, ?, ?, ?)
                    """, "https://test.com/5", "Test", "Rollback Test", 6000000, "Netanya")
                
                # Raise error to trigger rollback
                raise ValueError("Test error")
        except ValueError:
            pass
        
        # Verify rolled back
        if db.backend == DatabaseBackend.POSTGRESQL:
            row = await db.fetchrow("SELECT * FROM properties WHERE url = $1", "https://test.com/5")
        else:  # SQLite
            row = await db.fetchrow("SELECT * FROM properties WHERE url = ?", "https://test.com/5")
        
        assert row is None
        
        # Clean up
        if db.backend == DatabaseBackend.POSTGRESQL:
            await db.execute("DELETE FROM properties WHERE url = $1", "https://test.com/4")
        else:  # SQLite
            await db.execute("DELETE FROM properties WHERE url = ?", "https://test.com/4")
        
    finally:
        await db.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_sqlite_schema_initialization():
    """Test SQLite schema initialization"""
    # Only run for SQLite
    if detect_database_backend() != DatabaseBackend.SQLITE:
        pytest.skip("SQLite-specific test")
    
    db = DatabaseConnection()
    await db.connect()
    
    try:
        # Initialize schema
        await initialize_sqlite_schema(db)
        
        # Verify tables exist
        tables = await db.fetch("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name IN ('properties', 'valuations')
        """)
        
        assert len(tables) == 2
        table_names = {table["name"] for table in tables}
        assert "properties" in table_names
        assert "valuations" in table_names
        
        # Verify indexes exist
        indexes = await db.fetch("""
            SELECT name FROM sqlite_master 
            WHERE type='index' AND name LIKE 'idx_%'
        """)
        
        assert len(indexes) >= 3
        
    finally:
        await db.close()
