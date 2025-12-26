"""
LLM provider utility for initializing different chat models.
"""

import os
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI


def create_llm(
    provider: str,
    model_name: str,
    temperature: float = 0.3,
    api_key: Optional[str] = None,
) -> object:
    """
    Create a LangChain chat model based on the provider and model name.

    Args:
        provider: One of 'openai', 'anthropic', 'google'
        model_name: Specific model name (e.g., 'gpt-4', 'claude-3-opus', 'gemini-1.5-pro')
        temperature: LLM temperature
        api_key: Optional API key (will use env var if not provided)

    Returns:
        A LangChain chat model instance
    """
    provider = provider.lower()

    if provider == "openai":
        return ChatOpenAI(
            model=model_name,
            temperature=temperature,
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
        )
    elif provider == "anthropic":
        return ChatAnthropic(
            model_name=model_name,
            temperature=temperature,
            anthropic_api_key=api_key or os.getenv("ANTHROPIC_API_KEY"),
        )
    elif provider == "google":
        return ChatGoogleGenerativeAI(
            model=model_name,
            temperature=temperature,
            google_api_key=api_key or os.getenv("GEMINI_API_KEY"),
        )
    else:
        raise ValueError(f"Unsupported provider: {provider}")
