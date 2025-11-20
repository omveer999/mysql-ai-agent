"""Storage for database connection configurations using SQLite"""

import sqlite3
import os
from typing import Optional, List, Dict
from cryptography.fernet import Fernet


class ConfigStorage:
    """Manages storage of MySQL connection configurations in SQLite database"""
    
    def __init__(self, db_path: str = "config.db"):
        """Initialize config storage
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._init_database()
        self._init_encryption()
    
    def _init_database(self):
        """Initialize SQLite database with connections and LLM config tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS database_connections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                host TEXT NOT NULL,
                port INTEGER NOT NULL DEFAULT 3306,
                user TEXT NOT NULL,
                password_encrypted TEXT NOT NULL,
                database TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS llm_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                api_key_encrypted TEXT NOT NULL,
                model TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def _init_encryption(self):
        """Initialize encryption key for passwords"""
        key_file = ".encryption_key"
        
        if os.path.exists(key_file):
            with open(key_file, 'rb') as f:
                key = f.read()
        else:
            # Generate new key
            key = Fernet.generate_key()
            with open(key_file, 'wb') as f:
                f.write(key)
            # Set restrictive permissions
            os.chmod(key_file, 0o600)
        
        self.cipher = Fernet(key)
    
    def _encrypt_password(self, password: str) -> str:
        """Encrypt password"""
        return self.cipher.encrypt(password.encode()).decode()
    
    def _decrypt_password(self, encrypted_password: str) -> str:
        """Decrypt password"""
        return self.cipher.decrypt(encrypted_password.encode()).decode()
    
    def add_connection(
        self,
        name: str,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str
    ) -> int:
        """Add a new database connection configuration
        
        Args:
            name: Unique name for this connection
            host: MySQL host
            port: MySQL port
            user: MySQL username
            password: MySQL password
            database: Database name
            
        Returns:
            Connection ID
            
        Raises:
            sqlite3.IntegrityError: If name already exists
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        encrypted_password = self._encrypt_password(password)
        
        try:
            cursor.execute("""
                INSERT INTO database_connections 
                (name, host, port, user, password_encrypted, database)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, host, port, user, encrypted_password, database))
            
            connection_id = cursor.lastrowid
            conn.commit()
            return connection_id
        except sqlite3.IntegrityError:
            raise ValueError(f"Connection name '{name}' already exists")
        finally:
            conn.close()
    
    def get_connection(self, connection_id: Optional[int] = None, name: Optional[str] = None) -> Optional[Dict]:
        """Get connection configuration by ID or name
        
        Args:
            connection_id: Connection ID
            name: Connection name
            
        Returns:
            Connection dict with decrypted password, or None if not found
        """
        if not connection_id and not name:
            return None
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if connection_id:
            cursor.execute("""
                SELECT id, name, host, port, user, password_encrypted, database, created_at
                FROM database_connections
                WHERE id = ?
            """, (connection_id,))
        else:
            cursor.execute("""
                SELECT id, name, host, port, user, password_encrypted, database, created_at
                FROM database_connections
                WHERE name = ?
            """, (name,))
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return {
            'id': row[0],
            'name': row[1],
            'host': row[2],
            'port': row[3],
            'user': row[4],
            'password': self._decrypt_password(row[5]),
            'database': row[6],
            'created_at': row[7]
        }
    
    def list_connections(self) -> List[Dict]:
        """List all stored connections (without passwords)
        
        Returns:
            List of connection dicts (passwords not included)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name, host, port, user, database, created_at
            FROM database_connections
            ORDER BY created_at DESC
        """)
        
        rows = cursor.fetchall()
        conn.close()
        
        return [
            {
                'id': row[0],
                'name': row[1],
                'host': row[2],
                'port': row[3],
                'user': row[4],
                'database': row[5],
                'created_at': row[6]
            }
            for row in rows
        ]
    
    def delete_connection(self, connection_id: Optional[int] = None, name: Optional[str] = None) -> bool:
        """Delete a connection configuration
        
        Args:
            connection_id: Connection ID
            name: Connection name
            
        Returns:
            True if deleted, False if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if connection_id:
            cursor.execute("DELETE FROM database_connections WHERE id = ?", (connection_id,))
        else:
            cursor.execute("DELETE FROM database_connections WHERE name = ?", (name,))
        
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        
        return deleted
    
    def save_llm_config(self, provider: str, api_key: str, model: str) -> bool:
        """Save LLM configuration
        
        Args:
            provider: LLM provider name
            api_key: API key
            model: Model name
            
        Returns:
            True if successful
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        encrypted_api_key = self._encrypt_password(api_key)
        
        # Delete existing config (only one config allowed)
        cursor.execute("DELETE FROM llm_config")
        
        # Insert new config
        cursor.execute("""
            INSERT INTO llm_config (provider, api_key_encrypted, model)
            VALUES (?, ?, ?)
        """, (provider, encrypted_api_key, model))
        
        conn.commit()
        conn.close()
        return True
    
    def get_llm_config(self) -> Optional[Dict]:
        """Get stored LLM configuration
        
        Returns:
            Dictionary with provider, api_key, and model, or None if not found
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT provider, api_key_encrypted, model, updated_at
            FROM llm_config
            ORDER BY updated_at DESC
            LIMIT 1
        """)
        
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            return None
        
        return {
            'provider': row[0],
            'api_key': self._decrypt_password(row[1]),
            'model': row[2],
            'updated_at': row[3]
        }
    
    def has_llm_config(self) -> bool:
        """Check if LLM configuration exists
        
        Returns:
            True if config exists, False otherwise
        """
        return self.get_llm_config() is not None

