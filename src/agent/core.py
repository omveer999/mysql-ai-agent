"""Core agent orchestration"""

from typing import Dict, List, Any, Optional, Tuple
from ..database.connection_manager import ConnectionManager
from ..database.config_storage import ConfigStorage
from .schema_manager import SchemaManager
from .query_generator import QueryGenerator
from .query_executor import QueryExecutor
from ..llm.base import BaseLLM
from ..utils.formatters import format_query_response, format_insights


class MySQLAgent:
    """Main agent class that orchestrates all components"""
    
    def __init__(self, llm_client: BaseLLM, load_stored_connections: bool = False):
        """Initialize MySQL agent
        
        Args:
            llm_client: LLM client instance
            load_stored_connections: If True, load all stored connections into pool on startup
        """
        self.config_storage = ConfigStorage()
        self.connection_manager = ConnectionManager()
        self.schema_manager = SchemaManager(self.connection_manager)
        self.llm_client = llm_client
        self.query_generator = QueryGenerator(llm_client)
        self.query_executor = QueryExecutor(self.connection_manager)
        
        self.query_history: List[Dict[str, Any]] = []
        self.conversation_context: List[str] = []
        
        # Optionally load all stored connections
        if load_stored_connections:
            self.load_all_connections()
    
    def set_llm_provider(self, provider: str, api_key: str, model: Optional[str] = None) -> Tuple[bool, str]:
        """Set or change LLM provider dynamically
        
        Args:
            provider: LLM provider name ('openai', 'groq', or 'claude')
            api_key: API key for the provider
            model: Optional model name (uses default if not provided)
            
        Returns:
            Tuple of (success, message)
        """
        try:
            from ..llm.factory import create_llm_client_direct
            new_llm_client = create_llm_client_direct(provider, api_key, model)
            
            # Update LLM client and regenerate query generator
            self.llm_client = new_llm_client
            self.query_generator = QueryGenerator(new_llm_client)
            
            return True, f"LLM provider changed to {provider.upper()}"
        except Exception as e:
            return False, f"Failed to set LLM provider: {str(e)}"
    
    def get_llm_info(self) -> Dict[str, Any]:
        """Get current LLM provider information
        
        Returns:
            Dictionary with provider, model, and status
        """
        provider_name = type(self.llm_client).__name__.replace('Client', '').lower()
        return {
            'provider': provider_name,
            'model': self.llm_client.model,
            'status': 'active'
        }
    
    def add_connection(
        self,
        name: str,
        host: str,
        port: int,
        user: str,
        password: str,
        database: str
    ) -> Tuple[bool, str]:
        """Add a new database connection
        
        Args:
            name: Connection name
            host: MySQL host
            port: MySQL port
            user: MySQL username
            password: MySQL password
            database: Database name
            
        Returns:
            Tuple of (success, message)
        """
        try:
            # Store in config storage
            connection_id = self.config_storage.add_connection(
                name, host, port, user, password, database
            )
            
            # Create connection pool
            self.connection_manager.create_connection_pool(
                name, host, port, user, password, database
            )
            
            return True, f"Connection '{name}' added successfully (ID: {connection_id})"
            
        except ValueError as e:
            return False, str(e)
        except ConnectionError as e:
            return False, str(e)
        except Exception as e:
            return False, f"Failed to add connection: {str(e)}"
    
    def set_active_connection(self, name: str) -> Tuple[bool, str]:
        """Set active database connection
        
        Args:
            name: Connection name
            
        Returns:
            Tuple of (success, message)
        """
        # First check if connection exists in pool
        if self.connection_manager.set_current_connection(name):
            return True, f"Active connection set to '{name}'"
        
        # If not in pool, try to load from storage
        conn_config = self.config_storage.get_connection(name=name)
        if not conn_config:
            return False, f"Connection '{name}' not found"
        
        # Load connection into pool
        try:
            self.connection_manager.create_connection_pool(
                conn_config['name'],
                conn_config['host'],
                conn_config['port'],
                conn_config['user'],
                conn_config['password'],
                conn_config['database']
            )
            
            # Now set as active
            if self.connection_manager.set_current_connection(name):
                return True, f"Active connection set to '{name}'"
            else:
                return False, f"Failed to activate connection '{name}'"
                
        except ConnectionError as e:
            return False, f"Failed to connect: {str(e)}"
        except Exception as e:
            return False, f"Error loading connection: {str(e)}"
    
    def list_connections(self) -> List[Dict[str, Any]]:
        """List all stored connections
        
        Returns:
            List of connection dictionaries
        """
        return self.config_storage.list_connections()
    
    def load_all_connections(self) -> Tuple[int, int]:
        """Load all stored connections into connection pool
        
        Returns:
            Tuple of (loaded_count, failed_count)
        """
        connections = self.config_storage.list_connections()
        loaded = 0
        failed = 0
        
        for conn in connections:
            # Check if already loaded
            if conn['name'] in self.connection_manager.pools:
                continue
            
            # Get full connection details
            conn_config = self.config_storage.get_connection(name=conn['name'])
            if not conn_config:
                failed += 1
                continue
            
            try:
                self.connection_manager.create_connection_pool(
                    conn_config['name'],
                    conn_config['host'],
                    conn_config['port'],
                    conn_config['user'],
                    conn_config['password'],
                    conn_config['database']
                )
                loaded += 1
            except Exception:
                failed += 1
        
        return loaded, failed
    
    def load_schema_manual(self, schema_text: str, database_name: Optional[str] = None) -> Tuple[bool, str]:
        """Load schema from manual text description
        
        Args:
            schema_text: Schema description text
            database_name: Optional database name
            
        Returns:
            Tuple of (success, message)
        """
        try:
            self.schema_manager.parse_manual_schema(schema_text, database_name)
            return True, "Schema loaded successfully from manual description"
        except Exception as e:
            return False, f"Failed to parse schema: {str(e)}"
    
    def load_schema_introspect(
        self,
        connection_name: Optional[str] = None,
        database_name: Optional[str] = None
    ) -> Tuple[bool, str]:
        """Load schema by auto-introspection
        
        Args:
            connection_name: Connection name (defaults to current)
            database_name: Database name (optional)
            
        Returns:
            Tuple of (success, message)
        """
        try:
            schema = self.schema_manager.introspect_schema(connection_name, database_name)
            table_count = len(schema.get('tables', {}))
            return True, f"Schema introspected successfully. Found {table_count} table(s)."
        except Exception as e:
            return False, f"Failed to introspect schema: {str(e)}"
    
    def get_schema(self) -> Dict[str, Any]:
        """Get current schema
        
        Returns:
            Schema dictionary
        """
        return self.schema_manager.get_schema()
    
    def query(self, question: str, connection_name: Optional[str] = None, use_vertical: Optional[bool] = None) -> Dict[str, Any]:
        """Execute a natural language query
        
        Args:
            question: Natural language question
            connection_name: Connection name to use (defaults to current)
            
        Returns:
            Complete query response dictionary
        """
        # Check if question is about schema/structure
        question_lower = question.lower()
        schema_keywords = ['schema', 'structure', 'tables', 'columns', 'database structure', 
                          'understand the schema', 'show schema', 'what tables', 'what columns']
        
        is_schema_question = any(keyword in question_lower for keyword in schema_keywords)
        
        # Get schema context
        schema_context = self.schema_manager.get_schema_context_for_llm()
        
        if not schema_context or schema_context == "No schema loaded.":
            # If asking about schema, try to auto-introspect
            if is_schema_question:
                current_conn = connection_name or self.connection_manager.get_current_connection_name()
                if current_conn:
                    success, message = self.load_schema_introspect(connection_name)
                    if success:
                        schema_context = self.schema_manager.get_schema_context_for_llm()
                        # Return schema information instead of trying to query
                        return {
                            'success': True,
                            'query': 'SCHEMA_INTROSPECTION',
                            'results': None,
                            'error': None,
                            'row_count': 0,
                            'message': message,
                            'schema': schema_context
                        }
                    else:
                        return {
                            'success': False,
                            'query': None,
                            'results': None,
                            'error': f'Failed to introspect schema: {message}',
                            'row_count': 0,
                            'message': f'Failed to introspect schema: {message}. Please use "schema introspect" command.'
                        }
                else:
                    return {
                        'success': False,
                        'query': None,
                        'results': None,
                        'error': 'No active connection. Please connect to a database first.',
                        'row_count': 0,
                        'message': 'No active connection. Please connect to a database first, then use "schema introspect" command.'
                    }
            else:
                return {
                    'success': False,
                    'query': None,
                    'results': None,
                    'error': 'No schema loaded. Please load schema first.',
                    'row_count': 0,
                    'message': 'No schema loaded. Please use "schema introspect" command to load schema first.'
                }
        
        # Generate SQL query
        success, sql_query, error = self.query_generator.generate_and_validate(
            question, schema_context
        )
        
        if not success:
            return {
                'success': False,
                'query': None,
                'results': None,
                'error': error,
                'row_count': 0,
                'message': f'Failed to generate query: {error}'
            }
        
        # Execute query
        result = self.query_executor.execute_query_with_metadata(sql_query, connection_name)
        
        # Add to history
        history_entry = {
            'question': question,
            'query': result['query_executed'],
            'success': result['success'],
            'row_count': result['row_count'],
            'timestamp': self._get_timestamp()
        }
        self.query_history.append(history_entry)
        
        # Add to conversation context
        self.conversation_context.append(f"Q: {question}\nA: {result['row_count']} rows returned")
        
        # Format response
        response = format_query_response(
            result['success'],
            result['query_executed'],
            result['results'],
            result['error'],
            result['row_count']
        )
        
        # Determine if vertical format should be used
        if use_vertical is None:
            from ..utils.formatters import should_use_vertical_format
            use_vertical = should_use_vertical_format(question, result['query_executed'])
        
        response['use_vertical'] = use_vertical
        
        # Add insights if successful
        if result['success'] and result['results']:
            response['insights'] = format_insights(result['results'], result['query_executed'])
        
        return response
    
    def get_query_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get query history
        
        Args:
            limit: Maximum number of recent queries to return
            
        Returns:
            List of query history entries
        """
        return self.query_history[-limit:] if self.query_history else []
    
    def clear_history(self):
        """Clear query history"""
        self.query_history = []
        self.conversation_context = []
    
    def _get_timestamp(self) -> str:
        """Get current timestamp string"""
        from datetime import datetime
        return datetime.now().isoformat()

