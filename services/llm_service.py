"""
LLM Service - Abstraction layer for multiple LLM providers.

Supports:
- Claude (Anthropic)
- Ollama (Local models)
- OpenAI (for later)
"""
import asyncio
import json
from typing import List, Dict, Optional
from abc import ABC, abstractmethod

from config import settings
from utils.logger import get_logger
from utils.decorators import retry

logger = get_logger(__name__)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate(self, messages: List[Dict], **kwargs) -> str:
        """Generate a response from the LLM."""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is available."""
        pass


class ClaudeProvider(LLMProvider):
    """Claude (Anthropic) LLM Provider."""

    def __init__(self):
        """Initialize Claude provider."""
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=settings.anthropic_api_key)
            self.model = settings.llm_model
            logger.info(f"Claude provider initialized with model: {self.model}")
        except ImportError:
            logger.error("anthropic package not installed")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Claude provider: {e}")
            raise

    async def generate(self, messages: List[Dict], **kwargs) -> str:
        """Generate response using Claude API."""
        try:
            # Run in thread pool to avoid blocking
            response = await asyncio.to_thread(
                self._call_claude_sync,
                messages,
                **kwargs
            )
            return response
        except Exception as e:
            logger.error(f"Claude generation failed: {e}")
            raise

    def _call_claude_sync(self, messages: List[Dict], **kwargs) -> str:
        """Synchronous Claude API call."""
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=kwargs.get("max_tokens", settings.llm_max_tokens),
                temperature=kwargs.get("temperature", settings.llm_temperature),
                messages=messages,
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Claude API error: {e}")
            raise

    async def health_check(self) -> bool:
        """Check Claude API availability."""
        try:
            response = await asyncio.to_thread(
                self.client.messages.create,
                model=self.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "Hi"}],
            )
            logger.info("Claude health check: OK")
            return True
        except Exception as e:
            logger.warning(f"Claude health check failed: {e}")
            return False


class OllamaProvider(LLMProvider):
    """Ollama Local LLM Provider."""

    def __init__(self):
        """Initialize Ollama provider."""
        try:
            import requests
            self.requests = requests
            self.base_url = settings.ollama_base_url
            self.model = settings.ollama_model
            logger.info(f"Ollama provider initialized: {self.base_url}/{self.model}")
        except ImportError:
            logger.error("requests package not installed")
            raise

    async def generate(self, messages: List[Dict], **kwargs) -> str:
        """Generate response using Ollama API."""
        try:
            # Convert message format for Ollama
            prompt = self._format_messages(messages)
            
            # Run in thread pool to avoid blocking
            response = await asyncio.to_thread(
                self._call_ollama_sync,
                prompt,
                **kwargs
            )
            return response
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            raise

    def _call_ollama_sync(self, prompt: str, **kwargs) -> str:
        """Synchronous Ollama API call."""
        try:
            url = f"{self.base_url}/api/generate"
            
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "temperature": kwargs.get("temperature", settings.llm_temperature),
            }
            
            response = self.requests.post(url, json=payload, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "").strip()
        except self.requests.exceptions.ConnectionError:
            logger.error(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Make sure Ollama is running with: ollama serve"
            )
            raise
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            raise

    def _format_messages(self, messages: List[Dict]) -> str:
        """Convert messages to Ollama prompt format."""
        prompt_parts = []
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                prompt_parts.append(f"System: {content}")
            elif role == "user":
                prompt_parts.append(f"User: {content}")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}")
        
        prompt_parts.append("Assistant:")
        return "\n".join(prompt_parts)

    async def health_check(self) -> bool:
        """Check Ollama availability."""
        try:
            response = await asyncio.to_thread(
                self._call_ollama_sync,
                "Hi"
            )
            logger.info("Ollama health check: OK")
            return True
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False


class OpenAIProvider(LLMProvider):
    """OpenAI LLM Provider (stub for future)."""

    def __init__(self):
        """Initialize OpenAI provider."""
        try:
            from openai import OpenAI
            self.client = OpenAI(api_key=settings.openai_api_key)
            self.model = settings.llm_model
            logger.info(f"OpenAI provider initialized with model: {self.model}")
        except ImportError:
            logger.error("openai package not installed")
            raise

    async def generate(self, messages: List[Dict], **kwargs) -> str:
        """Generate response using OpenAI API."""
        try:
            response = await asyncio.to_thread(
                self._call_openai_sync,
                messages,
                **kwargs
            )
            return response
        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}")
            raise

    def _call_openai_sync(self, messages: List[Dict], **kwargs) -> str:
        """Synchronous OpenAI API call."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                max_tokens=kwargs.get("max_tokens", settings.llm_max_tokens),
                temperature=kwargs.get("temperature", settings.llm_temperature),
                messages=messages,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise

    async def health_check(self) -> bool:
        """Check OpenAI API availability."""
        try:
            response = await asyncio.to_thread(
                self._call_openai_sync,
                [{"role": "user", "content": "Hi"}],
            )
            logger.info("OpenAI health check: OK")
            return True
        except Exception as e:
            logger.warning(f"OpenAI health check failed: {e}")
            return False


class LLMService:
    """
    Main LLM Service - Routes to the appropriate provider.
    
    Handles provider initialization, health checks, and fallbacks.
    """

    def __init__(self):
        """Initialize LLM service."""
        self.provider: Optional[LLMProvider] = None
        self.provider_name = settings.llm_provider.lower()
        self._init_provider()

    def _init_provider(self):
        """Initialize the configured LLM provider."""
        try:
            if self.provider_name == "anthropic" or self.provider_name == "claude":
                self.provider = ClaudeProvider()
            elif self.provider_name == "ollama":
                self.provider = OllamaProvider()
            elif self.provider_name == "openai":
                self.provider = OpenAIProvider()
            else:
                raise ValueError(
                    f"Unknown LLM_PROVIDER: {self.provider_name}. "
                    f"Options: anthropic, claude, ollama, openai"
                )
            logger.info(f"LLM Service initialized with provider: {self.provider_name}")
        except Exception as e:
            logger.error(f"Failed to initialize LLM provider: {e}")
            self.provider = None

    async def initialize(self) -> bool:
        """
        Initialize and test the LLM provider.
        
        Returns:
            bool: True if provider is healthy, False otherwise
        """
        if not self.provider:
            logger.error("LLM provider not initialized")
            return False

        try:
            is_healthy = await self.provider.health_check()
            if is_healthy:
                logger.info(f"LLM provider healthy: {self.provider_name}")
                return True
            else:
                logger.warning(f"LLM provider health check failed: {self.provider_name}")
                return False
        except Exception as e:
            logger.error(f"LLM health check error: {e}")
            return False

    async def generate_response(
        self,
        context: List[Dict],
        user_message: str,
        timeout: int = 30,
        **kwargs
    ) -> str:
        """
        Generate an LLM response.
        
        Args:
            context: Conversation context (list of messages)
            user_message: Current user message
            timeout: Response timeout in seconds
            **kwargs: Additional provider-specific arguments
        
        Returns:
            str: Generated response
        """
        if not self.provider:
            raise RuntimeError("LLM provider not initialized")

        try:
            # Build messages for the LLM
            messages = context + [{"role": "user", "content": user_message}]

            # Generate response with timeout
            response = await asyncio.wait_for(
                self.provider.generate(messages, **kwargs),
                timeout=timeout
            )

            logger.debug(f"LLM response generated ({self.provider_name})")
            return response

        except asyncio.TimeoutError:
            error_msg = f"LLM response timeout after {timeout} seconds"
            logger.error(error_msg)
            raise TimeoutError(error_msg)
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise

    def is_available(self) -> bool:
        """Check if LLM service is available."""
        return self.provider is not None

    async def shutdown(self) -> None:
        """Shutdown the LLM service."""
        logger.info("LLM service shutdown")
        self.provider = None
