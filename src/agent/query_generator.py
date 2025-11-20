"""Natural language to SQL query generation"""

from typing import Optional, Tuple
from ..llm.base import BaseLLM
from ..utils.validators import SQLValidator


class QueryGenerator:
    """Generates SQL queries from natural language using LLM"""
    
    def __init__(self, llm_client: BaseLLM):
        """Initialize query generator
        
        Args:
            llm_client: LLM client instance
        """
        self.llm_client = llm_client
    
    def generate_query(
        self,
        question: str,
        schema_context: str
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """Generate SQL query from natural language question
        
        Args:
            question: Natural language question
            schema_context: Database schema context string
            
        Returns:
            Tuple of (success, sql_query, error_message)
        """
        if not question or not question.strip():
            return False, None, "Question is empty"
        
        try:
            # Generate SQL using LLM
            sql_query = self.llm_client.generate_sql(question, schema_context)
            
            if not sql_query:
                return False, None, "LLM did not generate a query"
            
            # Validate the generated query
            is_valid, error, sanitized_query = SQLValidator.validate_query(sql_query, add_limit=True)
            
            if not is_valid:
                return False, None, f"Generated query failed validation: {error}"
            
            return True, sanitized_query, None
            
        except Exception as e:
            return False, None, f"Error generating query: {str(e)}"
    
    def generate_and_validate(
        self,
        question: str,
        schema_context: str,
        max_retries: int = 2
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """Generate SQL query with retry logic
        
        Args:
            question: Natural language question
            schema_context: Database schema context string
            max_retries: Maximum number of retry attempts
            
        Returns:
            Tuple of (success, sql_query, error_message)
        """
        for attempt in range(max_retries + 1):
            success, sql_query, error = self.generate_query(question, schema_context)
            
            if success:
                return True, sql_query, None
            
            if attempt < max_retries:
                # Add more context to prompt for retry
                enhanced_question = f"{question}\n\nNote: Previous attempt failed: {error}. Please ensure the query is valid MySQL SELECT syntax."
                question = enhanced_question
            else:
                return False, None, error
        
        return False, None, "Failed to generate valid query after retries"

