"""Database setup for feedback system using SQLite"""

import sqlite3
import json
from pathlib import Path
from typing import Optional
from backend.utils.logging_utils import setup_logger

logger = setup_logger(__name__)

# Database path
DB_PATH = Path(__file__).parent.parent / "data" / "feedback.db"


def get_connection():
    """Get database connection with proper configuration"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row  # Enable column access by name
    return conn


def init_database():
    """Initialize database with required tables and indexes"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Create message_metadata table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS message_metadata (
                message_id TEXT PRIMARY KEY,
                chat_id INTEGER NOT NULL,
                query TEXT NOT NULL,
                answer TEXT NOT NULL,
                agent_used TEXT NOT NULL,
                sources TEXT,
                timestamp TEXT NOT NULL,
                feedback_received INTEGER DEFAULT 0
            )
        """)
        
        # Create feedback_entries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback_entries (
                id TEXT PRIMARY KEY,
                timestamp TEXT NOT NULL,
                chat_id INTEGER NOT NULL,
                query TEXT NOT NULL,
                answer TEXT NOT NULL,
                agent_used TEXT NOT NULL,
                sources TEXT,
                rating TEXT NOT NULL,
                comment TEXT,
                message_id TEXT NOT NULL,
                FOREIGN KEY (message_id) REFERENCES message_metadata(message_id)
            )
        """)
        
        # Create indexes for performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_timestamp 
            ON feedback_entries(timestamp)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_agent 
            ON feedback_entries(agent_used)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_rating 
            ON feedback_entries(rating)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_message_chat 
            ON message_metadata(chat_id)
        """)
        
        conn.commit()
        logger.info("Feedback database initialized successfully")
        
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def store_message_metadata(metadata: dict) -> bool:
    """Store message metadata for feedback correlation"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO message_metadata 
            (message_id, chat_id, query, answer, agent_used, sources, timestamp, feedback_received)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            metadata['message_id'],
            metadata['chat_id'],
            metadata['query'],
            metadata['answer'],
            metadata['agent_used'],
            metadata['sources'],
            metadata['timestamp'],
            metadata['feedback_received']
        ))
        conn.commit()
        return True
    except Exception as e:
        logger.error(f"Error storing message metadata: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def store_feedback_entry(entry: dict) -> bool:
    """Store feedback entry in database"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO feedback_entries 
            (id, timestamp, chat_id, query, answer, agent_used, sources, rating, comment, message_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            entry['id'],
            entry['timestamp'],
            entry['chat_id'],
            entry['query'],
            entry['answer'],
            entry['agent_used'],
            entry['sources'],
            entry['rating'],
            entry['comment'],
            entry['message_id']
        ))
        
        # Update message_metadata to mark feedback as received
        cursor.execute("""
            UPDATE message_metadata 
            SET feedback_received = 1 
            WHERE message_id = ?
        """, (entry['message_id'],))
        
        conn.commit()
        return True
    except Exception as e:
        logger.error(f"Error storing feedback entry: {e}")
        conn.rollback()
        return False
    finally:
        conn.close()


def get_message_metadata(message_id: str) -> Optional[dict]:
    """Retrieve message metadata by message_id"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT * FROM message_metadata WHERE message_id = ?
        """, (message_id,))
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
    finally:
        conn.close()


def check_feedback_exists(message_id: str, chat_id: int) -> bool:
    """Check if feedback already exists for a message"""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT COUNT(*) FROM feedback_entries 
            WHERE message_id = ? AND chat_id = ?
        """, (message_id, chat_id))
        count = cursor.fetchone()[0]
        return count > 0
    finally:
        conn.close()


# Initialize database on module import
try:
    init_database()
except Exception as e:
    logger.error(f"Failed to initialize database on import: {e}")
