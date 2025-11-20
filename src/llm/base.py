"""Base LLM interface for multiple providers"""

from abc import ABC, abstractmethod
from typing import Optional


class BaseLLM(ABC):
    """Abstract base class for LLM providers"""
    
    def __init__(self, api_key: str, model: str):
        """Initialize LLM client
        
        Args:
            api_key: API key for the provider
            model: Model name to use
        """
        self.api_key = api_key
        self.model = model
    
    @abstractmethod
    def generate_sql(self, prompt: str, schema: str) -> str:
        """Generate SQL query from natural language prompt
        
        Args:
            prompt: Natural language question
            schema: Database schema context
            
        Returns:
            Generated SQL query string
        """
        pass
    
    @abstractmethod
    def validate_response(self, response: str) -> bool:
        """Validate LLM response format
        
        Args:
            response: LLM response string
            
        Returns:
            True if response is valid, False otherwise
        """
        pass
    
    def _extract_sql_from_response(self, response: str) -> str:
        """Extract SQL query from LLM response (handles markdown code blocks)
        
        Args:
            response: LLM response that may contain SQL in code blocks
            
        Returns:
            Extracted SQL query
        """
        # Look for SQL code blocks
        sql_patterns = [
            r'```sql\s*(.*?)\s*```',
            r'```\s*(SELECT.*?)\s*```',
            r'```\s*(.*?)\s*```',  # Generic code block
        ]
        
        for pattern in sql_patterns:
            import re
            match = re.search(pattern, response, re.DOTALL | re.IGNORECASE)
            if match:
                sql = match.group(1).strip()
                # Remove any leading/trailing whitespace and newlines
                sql = sql.strip()
                return sql
        
        # If no code block found, try to find SQL statement directly
        import re
        sql_match = re.search(r'(SELECT\s+.*?)(?:\n\n|\Z)', response, re.DOTALL | re.IGNORECASE)
        if sql_match:
            return sql_match.group(1).strip()
        
        # Return response as-is if no pattern matches
        return response.strip()

