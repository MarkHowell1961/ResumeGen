import os
from typing import AsyncIterator

import aiohttp
from openai import AsyncOpenAI

from ...models.llm import ModelInfo
from .base import BaseLLMProvider, LLMConfigurationError, LLMGenerationError


class OpenRouterProvider(BaseLLMProvider):
    """OpenRouter LLM provider using OpenAI-compatible API."""

    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
    OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self._client: AsyncOpenAI | None = None

    @property
    def name(self) -> str:
        return "openrouter"

    @property
    def display_name(self) -> str:
        return "OpenRouter"

    def _get_client(self) -> AsyncOpenAI:
        """Get or create the OpenAI client."""
        if not self.api_key:
            raise LLMConfigurationError(
                "OpenRouter API key not configured. Set OPENROUTER_API_KEY environment variable.",
                provider=self.name,
            )
        if not self._client:
            self._client = AsyncOpenAI(
                base_url=self.OPENROUTER_BASE_URL,
                api_key=self.api_key,
            )
        return self._client

    async def generate(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> str:
        """Generate a completion using OpenRouter."""
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            raise LLMGenerationError(
                f"OpenRouter generation failed: {e}",
                provider=self.name,
            ) from e

    async def generate_stream(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> AsyncIterator[str]:
        """Stream a completion using OpenRouter."""
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            stream = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            raise LLMGenerationError(
                f"OpenRouter streaming failed: {e}",
                provider=self.name,
            ) from e

    async def list_models(self) -> list[ModelInfo]:
        """Fetch available models from OpenRouter API."""
        if not self.api_key:
            # Return popular models without API key for display
            return self._get_default_models()

        try:
            async with aiohttp.ClientSession() as session:
                headers = {"Authorization": f"Bearer {self.api_key}"}
                async with session.get(
                    self.OPENROUTER_MODELS_URL, headers=headers
                ) as resp:
                    if resp.status != 200:
                        return self._get_default_models()

                    data = await resp.json()
                    models = []
                    for m in data.get("data", []):
                        # Filter to text models only
                        if m.get("architecture", {}).get("modality") == "text->text":
                            models.append(
                                ModelInfo(
                                    id=m["id"],
                                    name=m.get("name", m["id"]),
                                    provider="openrouter",
                                    context_length=m.get("context_length", 4096),
                                    cost_per_1k_input=m.get("pricing", {}).get(
                                        "prompt", 0
                                    )
                                    * 1000,
                                    cost_per_1k_output=m.get("pricing", {}).get(
                                        "completion", 0
                                    )
                                    * 1000,
                                    supports_streaming=True,
                                    description=m.get("description"),
                                )
                            )
                    # Sort by name
                    models.sort(key=lambda x: x.name)
                    return models
        except Exception:
            return self._get_default_models()

    def _get_default_models(self) -> list[ModelInfo]:
        """Return default popular models when API is unavailable."""
        return [
            ModelInfo(
                id="anthropic/claude-3.5-sonnet",
                name="Claude 3.5 Sonnet",
                provider="openrouter",
                context_length=200000,
                cost_per_1k_input=0.003,
                cost_per_1k_output=0.015,
                supports_streaming=True,
            ),
            ModelInfo(
                id="anthropic/claude-3-haiku",
                name="Claude 3 Haiku",
                provider="openrouter",
                context_length=200000,
                cost_per_1k_input=0.00025,
                cost_per_1k_output=0.00125,
                supports_streaming=True,
            ),
            ModelInfo(
                id="openai/gpt-4o",
                name="GPT-4o",
                provider="openrouter",
                context_length=128000,
                cost_per_1k_input=0.005,
                cost_per_1k_output=0.015,
                supports_streaming=True,
            ),
            ModelInfo(
                id="openai/gpt-4o-mini",
                name="GPT-4o Mini",
                provider="openrouter",
                context_length=128000,
                cost_per_1k_input=0.00015,
                cost_per_1k_output=0.0006,
                supports_streaming=True,
            ),
            ModelInfo(
                id="google/gemini-pro-1.5",
                name="Gemini Pro 1.5",
                provider="openrouter",
                context_length=1000000,
                cost_per_1k_input=0.00125,
                cost_per_1k_output=0.005,
                supports_streaming=True,
            ),
            ModelInfo(
                id="mistralai/mistral-large",
                name="Mistral Large",
                provider="openrouter",
                context_length=128000,
                cost_per_1k_input=0.002,
                cost_per_1k_output=0.006,
                supports_streaming=True,
            ),
            # Free models
            ModelInfo(
                id="mistralai/mistral-7b-instruct:free",
                name="Mistral 7B Instruct (Free)",
                provider="openrouter",
                context_length=32768,
                cost_per_1k_input=0,
                cost_per_1k_output=0,
                supports_streaming=True,
                description="Free tier model",
            ),
            ModelInfo(
                id="google/gemma-7b-it:free",
                name="Gemma 7B IT (Free)",
                provider="openrouter",
                context_length=8192,
                cost_per_1k_input=0,
                cost_per_1k_output=0,
                supports_streaming=True,
                description="Free tier model",
            ),
        ]

    async def is_available(self) -> bool:
        """Check if OpenRouter is available."""
        return bool(self.api_key)
