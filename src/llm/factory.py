"""Factory for creating LLM client instances"""

import os
import yaml
from typing import Optional
from .base import BaseLLM
from .openai_client import OpenAIClient
from .groq_client import GroqClient
from .claude_client import ClaudeClient


def create_llm_client(config_path: str = "config/config.yaml") -> BaseLLM:
    """Create LLM client based on configuration
    
    Args:
        config_path: Path to configuration YAML file
        
    Returns:
        LLM client instance
        
    Raises:
        ValueError: If configuration is invalid
        FileNotFoundError: If config file doesn't exist
    """
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    llm_config = config.get('llm', {})
    provider = llm_config.get('provider', 'openai').lower()
    
    # Resolve environment variables in API keys
    def resolve_env_var(value: str) -> str:
        if value.startswith('${') and value.endswith('}'):
            env_var = value[2:-1]
            return os.getenv(env_var, '')
        return value
    
    if provider == 'openai':
        openai_config = llm_config.get('openai', {})
        api_key = resolve_env_var(openai_config.get('api_key', ''))
        model = openai_config.get('model', 'gpt-4')
        
        if not api_key:
            raise ValueError("OpenAI API key not found in config or environment")
        
        return OpenAIClient(api_key=api_key, model=model)
    
    elif provider == 'groq':
        groq_config = llm_config.get('groq', {})
        api_key = resolve_env_var(groq_config.get('api_key', ''))
        model = groq_config.get('model', 'llama3-70b-8192')
        
        if not api_key:
            raise ValueError("Groq API key not found in config or environment")
        
        return GroqClient(api_key=api_key, model=model)
    
    elif provider == 'claude':
        claude_config = llm_config.get('claude', {})
        api_key = resolve_env_var(claude_config.get('api_key', ''))
        model = claude_config.get('model', 'claude-3-opus-20240229')
        
        if not api_key:
            raise ValueError("Claude API key not found in config or environment")
        
        return ClaudeClient(api_key=api_key, model=model)
    
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


def create_llm_client_direct(
    provider: str,
    api_key: str,
    model: Optional[str] = None
) -> BaseLLM:
    """Create LLM client directly from parameters (for dynamic configuration)
    
    Args:
        provider: LLM provider name ('openai', 'groq', or 'claude')
        api_key: API key for the provider
        model: Model name (optional, uses defaults if not provided)
        
    Returns:
        LLM client instance
        
    Raises:
        ValueError: If provider is invalid or API key is missing
    """
    provider = provider.lower()
    
    if not api_key:
        raise ValueError(f"{provider.capitalize()} API key is required")
    
    if provider == 'openai':
        return OpenAIClient(api_key=api_key, model=model or 'gpt-4')
    elif provider == 'groq':
        return GroqClient(api_key=api_key, model=model or 'llama-3.3-70b-versatile')
    elif provider == 'claude':
        return ClaudeClient(api_key=api_key, model=model or 'claude-3-opus-20240229')
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}. Supported: openai, groq, claude")

