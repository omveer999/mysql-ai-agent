"""Anthropic Claude LLM implementation"""

from anthropic import Anthropic
from typing import Optional
from .base import BaseLLM


class ClaudeClient(BaseLLM):
    """Anthropic Claude API client for SQL generation"""
    
    def __init__(self, api_key: str, model: str = "claude-3-opus-20240229"):
        """Initialize Claude client
        
        Args:
            api_key: Anthropic API key
            model: Model name (default: claude-3-opus-20240229)
        """
        super().__init__(api_key, model)
        self.client = Anthropic(api_key=api_key)
    
    def generate_sql(self, prompt: str, schema: str) -> str:
        """Generate SQL query using Claude API
        
        Args:
            prompt: Natural language question
            schema: Database schema context
            
        Returns:
            Generated SQL query string
        """
        system_prompt = """You are a SQL expert. Generate ONLY valid MySQL SELECT queries based on the database schema and user questions.

Rules:
1. Generate ONLY SELECT queries (never INSERT, UPDATE, DELETE, DROP, ALTER)
2. Use proper MySQL syntax
3. Include appropriate JOINs when needed
4. Add LIMIT clauses for safety (default: LIMIT 1000)
5. Return ONLY the SQL query, no explanations
6. Use table and column names exactly as provided in the schema
7. Handle NULL values appropriately
8. Use proper date/time functions for date comparisons

Database Schema:
{schema}

Respond with ONLY the SQL query in a code block."""
        
        user_prompt = f"Question: {prompt}\n\nGenerate a MySQL SELECT query to answer this question."
        
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                temperature=0.1,
                system=system_prompt.format(schema=schema),
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            sql_response = message.content[0].text
            return self._extract_sql_from_response(sql_response)
            
        except Exception as e:
            raise RuntimeError(f"Claude API error: {str(e)}")
    
    def validate_response(self, response: str) -> bool:
        """Validate Claude response
        
        Args:
            response: Response string
            
        Returns:
            True if response appears valid
        """
        if not response or not response.strip():
            return False
        
        # Check if response contains SQL-like content
        response_upper = response.upper()
        return 'SELECT' in response_upper

