from abc import ABC, abstractmethod
from typing import AsyncIterator

from ...models.llm import ModelInfo


class BaseLLMProvider(ABC):
    """Abstract base class for all LLM providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name identifier."""
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Human-readable provider name."""
        pass

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> str:
        """Generate a completion from the LLM.

        Args:
            prompt: The user prompt
            model: Model identifier
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate

        Returns:
            Generated text response
        """
        pass

    @abstractmethod
    async def generate_stream(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> AsyncIterator[str]:
        """Stream a completion from the LLM.

        Args:
            prompt: The user prompt
            model: Model identifier
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens to generate

        Yields:
            Text chunks as they're generated
        """
        pass

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        """List available models for this provider.

        Returns:
            List of available models with metadata
        """
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the provider is available and configured.

        Returns:
            True if provider can be used
        """
        pass


class LLMError(Exception):
    """Base exception for LLM operations."""

    def __init__(self, message: str, provider: str | None = None):
        self.provider = provider
        super().__init__(message)


class LLMConfigurationError(LLMError):
    """Provider is not properly configured."""
    pass


class LLMGenerationError(LLMError):
    """Error during text generation."""
    pass


class LLMModelNotFoundError(LLMError):
    """Requested model not found."""
    pass
