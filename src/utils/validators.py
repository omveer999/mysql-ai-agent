"""SQL query validation and safety checks"""

import re
from typing import Tuple, Optional


class SQLValidator:
    """Validates SQL queries for safety and correctness"""
    
    # Dangerous SQL keywords that should be blocked
    DANGEROUS_KEYWORDS = [
        'INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE',
        'TRUNCATE', 'REPLACE', 'GRANT', 'REVOKE', 'EXEC', 'EXECUTE',
        'CALL', 'SHOW', 'DESCRIBE', 'EXPLAIN'
    ]
    
    # SQL injection patterns
    INJECTION_PATTERNS = [
        r';\s*(DROP|DELETE|INSERT|UPDATE|ALTER)',
        r'--',
        r'/\*.*?\*/',
        r'UNION\s+SELECT',
        r';\s*--',
        r';\s*/\*',
    ]
    
    @staticmethod
    def is_select_only(query: str) -> Tuple[bool, Optional[str]]:
        """Check if query is SELECT only
        
        Args:
            query: SQL query string
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        query_upper = query.upper().strip()
        
        # Must start with SELECT
        if not query_upper.startswith('SELECT'):
            return False, "Query must be a SELECT statement"
        
        # Check for dangerous keywords
        for keyword in SQLValidator.DANGEROUS_KEYWORDS:
            # Use word boundaries to avoid false positives
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, query_upper, re.IGNORECASE):
                return False, f"Query contains forbidden keyword: {keyword}"
        
        return True, None
    
    @staticmethod
    def check_sql_injection(query: str) -> Tuple[bool, Optional[str]]:
        """Check for SQL injection patterns
        
        Args:
            query: SQL query string
            
        Returns:
            Tuple of (is_safe, error_message)
        """
        for pattern in SQLValidator.INJECTION_PATTERNS:
            if re.search(pattern, query, re.IGNORECASE | re.DOTALL):
                return False, f"Query contains potential SQL injection pattern: {pattern}"
        
        return True, None
    
    @staticmethod
    def add_limit_if_missing(query: str, default_limit: int = 1000) -> str:
        """Add LIMIT clause if missing
        
        Args:
            query: SQL query string
            default_limit: Default limit value
            
        Returns:
            Query with LIMIT clause added if missing
        """
        query_upper = query.upper()
        
        # Check if LIMIT already exists
        if 'LIMIT' in query_upper:
            return query
        
        # Check if it's a SELECT query
        if not query_upper.strip().startswith('SELECT'):
            return query
        
        # Add LIMIT at the end (before semicolon if present)
        if query.rstrip().endswith(';'):
            query = query.rstrip()[:-1]
            return f"{query} LIMIT {default_limit};"
        else:
            return f"{query} LIMIT {default_limit}"
    
    @staticmethod
    def validate_query(query: str, add_limit: bool = True) -> Tuple[bool, Optional[str], str]:
        """Comprehensive query validation
        
        Args:
            query: SQL query string
            add_limit: Whether to add LIMIT if missing
            
        Returns:
            Tuple of (is_valid, error_message, sanitized_query)
        """
        if not query or not query.strip():
            return False, "Query is empty", ""
        
        # Remove leading/trailing whitespace
        sanitized = query.strip()
        
        # Check if SELECT only
        is_valid, error = SQLValidator.is_select_only(sanitized)
        if not is_valid:
            return False, error, sanitized
        
        # Check for SQL injection
        is_safe, error = SQLValidator.check_sql_injection(sanitized)
        if not is_safe:
            return False, error, sanitized
        
        # Add LIMIT if requested
        if add_limit:
            sanitized = SQLValidator.add_limit_if_missing(sanitized)
        
        return True, None, sanitized
    
    @staticmethod
    def extract_table_names(query: str) -> list:
        """Extract table names from SELECT query (simple extraction)
        
        Args:
            query: SQL query string
            
        Returns:
            List of table names found in query
        """
        # Simple regex to find table names after FROM and JOIN
        tables = []
        
        # Find FROM clause
        from_match = re.search(r'\bFROM\s+(\w+)', query, re.IGNORECASE)
        if from_match:
            tables.append(from_match.group(1))
        
        # Find JOIN clauses
        join_matches = re.findall(r'\bJOIN\s+(\w+)', query, re.IGNORECASE)
        tables.extend(join_matches)
        
        return list(set(tables))  # Remove duplicates

