"""MySQL connection management with pooling and error handling"""

import mysql.connector
from mysql.connector import pooling, Error
from typing import Optional, Dict
import threading
from contextlib import contextmanager


class ConnectionManager:
    """Manages MySQL database connections with pooling"""
    
    def __init__(self):
        """Initialize connection manager"""
        self.pools: Dict[str, pooling.MySQLConnectionPool] = {}
        self.current_connection_name: Optional[str] = None
        self.lock = threading.Lock()
    
    def create_connection_pool(
        self,
        name: str,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str,
        pool_size: int = 5
    ) -> bool:
        """Create a connection pool for a database
        
        Args:
            name: Connection name
            host: MySQL host
            port: MySQL port
            user: MySQL username
            password: MySQL password
            database: Database name
            pool_size: Size of connection pool
            
        Returns:
            True if successful, False otherwise
        """
        try:
            pool_config = {
                'pool_name': f"pool_{name}",
                'pool_size': pool_size,
                'pool_reset_session': True,
                'host': host,
                'port': port,
                'user': user,
                'password': password,
                'database': database,
                'autocommit': False,
                'charset': 'utf8mb4',
                'collation': 'utf8mb4_unicode_ci',
                'connect_timeout': 10,
                'raise_on_warnings': False
            }
            
            pool = pooling.MySQLConnectionPool(**pool_config)
            
            # Test connection
            test_conn = pool.get_connection()
            test_conn.close()
            
            with self.lock:
                self.pools[name] = pool
                if not self.current_connection_name:
                    self.current_connection_name = name
            
            return True
            
        except Error as e:
            raise ConnectionError(f"Failed to create connection pool: {str(e)}")
    
    def set_current_connection(self, name: str) -> bool:
        """Set the current active connection
        
        Args:
            name: Connection name
            
        Returns:
            True if connection exists, False otherwise
        """
        with self.lock:
            if name in self.pools:
                self.current_connection_name = name
                return True
            return False
    
    def get_current_connection_name(self) -> Optional[str]:
        """Get the current active connection name"""
        return self.current_connection_name
    
    @contextmanager
    def get_connection(self, connection_name: Optional[str] = None):
        """Get a connection from the pool (context manager)
        
        Args:
            connection_name: Name of connection to use (defaults to current)
            
        Yields:
            MySQL connection object
            
        Raises:
            ConnectionError: If connection pool doesn't exist or connection fails
        """
        name = connection_name or self.current_connection_name
        
        if not name:
            raise ConnectionError("No active connection. Please connect to a database first.")
        
        if name not in self.pools:
            raise ConnectionError(f"Connection '{name}' not found. Please create connection first.")
        
        pool = self.pools[name]
        conn = None
        
        try:
            conn = pool.get_connection()
            yield conn
            conn.commit()
        except Error as e:
            if conn:
                conn.rollback()
            raise ConnectionError(f"Database error: {str(e)}")
        finally:
            if conn and conn.is_connected():
                conn.close()
    
    def test_connection(self, connection_name: Optional[str] = None) -> bool:
        """Test if a connection is working
        
        Args:
            connection_name: Name of connection to test (defaults to current)
            
        Returns:
            True if connection works, False otherwise
        """
        try:
            with self.get_connection(connection_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
            return True
        except Exception:
            return False
    
    def close_connection(self, name: str):
        """Close and remove a connection pool
        
        Args:
            name: Connection name to close
        """
        with self.lock:
            if name in self.pools:
                # Close all connections in pool
                pool = self.pools[name]
                try:
                    # Get all connections and close them
                    for _ in range(pool.pool_size):
                        try:
                            conn = pool.get_connection()
                            conn.close()
                        except:
                            pass
                except:
                    pass
                
                del self.pools[name]
                
                if self.current_connection_name == name:
                    self.current_connection_name = None
                    # Set to first available connection if any
                    if self.pools:
                        self.current_connection_name = next(iter(self.pools.keys()))
    
    def close_all(self):
        """Close all connection pools"""
        with self.lock:
            names = list(self.pools.keys())
            for name in names:
                self.close_connection(name)

