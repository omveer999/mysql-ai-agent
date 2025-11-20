"""Safe SQL query execution"""

from typing import Dict, List, Any, Optional, Tuple
from mysql.connector import Error as MySQLError
from ..database.connection_manager import ConnectionManager
from ..utils.validators import SQLValidator


class QueryExecutor:
    """Executes validated SQL queries safely"""
    
    def __init__(self, connection_manager: ConnectionManager):
        """Initialize query executor
        
        Args:
            connection_manager: Connection manager instance
        """
        self.connection_manager = connection_manager
    
    def execute_query(
        self,
        query: str,
        connection_name: Optional[str] = None
    ) -> Tuple[bool, Optional[List[Dict[str, Any]]], Optional[str]]:
        """Execute a validated SELECT query
        
        Args:
            query: SQL query string (must be validated)
            connection_name: Connection name to use (defaults to current)
            
        Returns:
            Tuple of (success, results, error_message)
            - success: True if query executed successfully
            - results: List of dictionaries (rows) if successful, None otherwise
            - error_message: Error message if failed, None otherwise
        """
        # Validate query before execution
        is_valid, error, sanitized_query = SQLValidator.validate_query(query, add_limit=True)
        
        if not is_valid:
            return False, None, error
        
        try:
            with self.connection_manager.get_connection(connection_name) as conn:
                cursor = conn.cursor(dictionary=True)
                
                try:
                    cursor.execute(sanitized_query)
                    results = cursor.fetchall()
                    
                    # Convert to list of dicts
                    rows = [dict(row) for row in results]
                    
                    return True, rows, None
                    
                except MySQLError as e:
                    return False, None, f"MySQL error: {str(e)}"
                finally:
                    cursor.close()
                    
        except ConnectionError as e:
            return False, None, f"Connection error: {str(e)}"
        except Exception as e:
            return False, None, f"Unexpected error: {str(e)}"
    
    def execute_query_with_metadata(
        self,
        query: str,
        connection_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute query and return results with metadata
        
        Args:
            query: SQL query string
            connection_name: Connection name to use
            
        Returns:
            Dictionary with:
            - success: bool
            - results: List of rows (if successful)
            - error: Error message (if failed)
            - row_count: Number of rows returned
            - query_executed: The actual query that was executed
        """
        is_valid, error, sanitized_query = SQLValidator.validate_query(query, add_limit=True)
        
        if not is_valid:
            return {
                'success': False,
                'results': None,
                'error': error,
                'row_count': 0,
                'query_executed': query
            }
        
        success, results, error_msg = self.execute_query(sanitized_query, connection_name)
        
        return {
            'success': success,
            'results': results if success else None,
            'error': error_msg,
            'row_count': len(results) if success and results else 0,
            'query_executed': sanitized_query
        }

