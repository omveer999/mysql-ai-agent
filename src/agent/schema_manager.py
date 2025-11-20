"""Schema management with manual parsing and auto-introspection"""

import re
from typing import Dict, List, Optional, Any
from ..database.connection_manager import ConnectionManager


class SchemaManager:
    """Manages database schema information"""
    
    def __init__(self, connection_manager: Optional[ConnectionManager] = None):
        """Initialize schema manager
        
        Args:
            connection_manager: Connection manager instance for auto-introspection
        """
        self.connection_manager = connection_manager
        self.schema: Dict[str, Any] = {
            'tables': {},
            'relationships': [],
            'database_name': None
        }
    
    def parse_manual_schema(self, schema_text: str, database_name: Optional[str] = None) -> Dict[str, Any]:
        """Parse manual schema description from text
        
        Expected format:
        Database: database_name
        Tables:
        - table1 (col1, col2, col3)
        - table2 (col1, col2)
        Relationships:
        - table1.col1 -> table2.col2
        
        Args:
            schema_text: Text description of schema
            database_name: Optional database name override
            
        Returns:
            Parsed schema dictionary
        """
        schema = {
            'tables': {},
            'relationships': [],
            'database_name': database_name
        }
        
        lines = schema_text.strip().split('\n')
        current_section = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect sections
            if line.lower().startswith('database:'):
                schema['database_name'] = line.split(':', 1)[1].strip()
                continue
            elif line.lower().startswith('tables:'):
                current_section = 'tables'
                continue
            elif line.lower().startswith('relationships:'):
                current_section = 'relationships'
                continue
            
            # Parse tables
            if current_section == 'tables':
                if line.startswith('-'):
                    # Format: - table_name (col1, col2, col3)
                    match = re.match(r'-\s*(\w+)\s*\((.*)\)', line)
                    if match:
                        table_name = match.group(1)
                        columns_str = match.group(2)
                        columns = [col.strip() for col in columns_str.split(',')]
                        
                        schema['tables'][table_name] = {
                            'columns': columns,
                            'column_types': {},  # Will be filled during introspection if available
                            'primary_key': None,
                            'foreign_keys': []
                        }
            
            # Parse relationships
            elif current_section == 'relationships':
                if line.startswith('-'):
                    # Format: - table1.col1 -> table2.col2
                    match = re.match(r'-\s*(\w+)\.(\w+)\s*->\s*(\w+)\.(\w+)', line)
                    if match:
                        from_table, from_col = match.group(1), match.group(2)
                        to_table, to_col = match.group(3), match.group(4)
                        
                        schema['relationships'].append({
                            'from_table': from_table,
                            'from_column': from_col,
                            'to_table': to_table,
                            'to_column': to_col
                        })
        
        self.schema = schema
        return schema
    
    def introspect_schema(self, connection_name: Optional[str] = None, database_name: Optional[str] = None) -> Dict[str, Any]:
        """Auto-introspect schema from MySQL database
        
        Args:
            connection_name: Connection name to use
            database_name: Database name (optional, uses connection's default if not provided)
            
        Returns:
            Introspected schema dictionary
            
        Raises:
            ConnectionError: If connection fails
        """
        if not self.connection_manager:
            raise ValueError("Connection manager not provided for introspection")
        
        schema = {
            'tables': {},
            'relationships': [],
            'database_name': database_name
        }
        
        with self.connection_manager.get_connection(connection_name) as conn:
            cursor = conn.cursor(dictionary=True)
            
            # Get database name if not provided
            if not database_name:
                cursor.execute("SELECT DATABASE() as db")
                result = cursor.fetchone()
                database_name = result['db'] if result else None
                schema['database_name'] = database_name
            
            if not database_name:
                raise ValueError("No database selected")
            
            # Get all tables
            cursor.execute("""
                SELECT TABLE_NAME
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_SCHEMA = %s
                AND TABLE_TYPE = 'BASE TABLE'
                ORDER BY TABLE_NAME
            """, (database_name,))
            
            tables = cursor.fetchall()
            
            for table in tables:
                table_name = table['TABLE_NAME']
                schema['tables'][table_name] = {
                    'columns': [],
                    'column_types': {},
                    'primary_key': None,
                    'foreign_keys': []
                }
                
                # Get columns
                cursor.execute("""
                    SELECT 
                        COLUMN_NAME,
                        DATA_TYPE,
                        IS_NULLABLE,
                        COLUMN_DEFAULT,
                        COLUMN_KEY,
                        EXTRA
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_SCHEMA = %s
                    AND TABLE_NAME = %s
                    ORDER BY ORDINAL_POSITION
                """, (database_name, table_name))
                
                columns = cursor.fetchall()
                for col in columns:
                    col_name = col['COLUMN_NAME']
                    schema['tables'][table_name]['columns'].append(col_name)
                    schema['tables'][table_name]['column_types'][col_name] = {
                        'type': col['DATA_TYPE'],
                        'nullable': col['IS_NULLABLE'] == 'YES',
                        'default': col['COLUMN_DEFAULT'],
                        'key': col['COLUMN_KEY'],
                        'extra': col['EXTRA']
                    }
                    
                    # Check if primary key
                    if col['COLUMN_KEY'] == 'PRI':
                        if not schema['tables'][table_name]['primary_key']:
                            schema['tables'][table_name]['primary_key'] = []
                        schema['tables'][table_name]['primary_key'].append(col_name)
                
                # Get foreign keys
                cursor.execute("""
                    SELECT 
                        COLUMN_NAME,
                        REFERENCED_TABLE_NAME,
                        REFERENCED_COLUMN_NAME
                    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
                    WHERE TABLE_SCHEMA = %s
                    AND TABLE_NAME = %s
                    AND REFERENCED_TABLE_NAME IS NOT NULL
                """, (database_name, table_name))
                
                foreign_keys = cursor.fetchall()
                for fk in foreign_keys:
                    schema['tables'][table_name]['foreign_keys'].append({
                        'column': fk['COLUMN_NAME'],
                        'referenced_table': fk['REFERENCED_TABLE_NAME'],
                        'referenced_column': fk['REFERENCED_COLUMN_NAME']
                    })
                    
                    # Add to relationships
                    schema['relationships'].append({
                        'from_table': table_name,
                        'from_column': fk['COLUMN_NAME'],
                        'to_table': fk['REFERENCED_TABLE_NAME'],
                        'to_column': fk['REFERENCED_COLUMN_NAME']
                    })
            
            cursor.close()
        
        self.schema = schema
        return schema
    
    def get_schema(self) -> Dict[str, Any]:
        """Get current schema
        
        Returns:
            Current schema dictionary
        """
        return self.schema
    
    def get_schema_context_for_llm(self) -> str:
        """Format schema as context string for LLM prompt
        
        Returns:
            Formatted schema description string
        """
        if not self.schema or not self.schema.get('tables'):
            return "No schema loaded."
        
        lines = []
        
        if self.schema.get('database_name'):
            lines.append(f"Database: {self.schema['database_name']}\n")
        
        lines.append("Tables:")
        for table_name, table_info in self.schema['tables'].items():
            columns = table_info.get('columns', [])
            column_details = []
            
            for col in columns:
                col_type = table_info.get('column_types', {}).get(col, {})
                type_str = col_type.get('type', 'unknown') if isinstance(col_type, dict) else 'unknown'
                nullable = col_type.get('nullable', False) if isinstance(col_type, dict) else False
                key = col_type.get('key', '') if isinstance(col_type, dict) else ''
                
                col_str = col
                if key == 'PRI':
                    col_str += " (PRIMARY KEY)"
                elif key == 'UNI':
                    col_str += " (UNIQUE)"
                if not nullable:
                    col_str += " (NOT NULL)"
                col_str += f" [{type_str}]"
                
                column_details.append(col_str)
            
            lines.append(f"- {table_name} ({', '.join(column_details)})")
        
        if self.schema.get('relationships'):
            lines.append("\nRelationships:")
            for rel in self.schema['relationships']:
                lines.append(
                    f"- {rel['from_table']}.{rel['from_column']} -> "
                    f"{rel['to_table']}.{rel['to_column']}"
                )
        
        return "\n".join(lines)
    
    def clear_schema(self):
        """Clear current schema"""
        self.schema = {
            'tables': {},
            'relationships': [],
            'database_name': None
        }

