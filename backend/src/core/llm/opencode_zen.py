import os
import json
from typing import AsyncIterator

import aiohttp

from ...models.llm import ModelInfo
from .base import BaseLLMProvider, LLMConfigurationError, LLMGenerationError


class OpenCodeZenProvider(BaseLLMProvider):
    """OpenCode Zen LLM provider using direct API calls.

    OpenCode Zen provides access to curated models including:
    - MiniMax M2.1 (FREE during beta) - excellent for analysis tasks
    - Grok Code Fast 1 (FREE during beta)
    - GLM 4.7 (FREE during beta)
    - Big Pickle (FREE during beta)
    - Claude Sonnet 4.5, Opus 4.5
    - GPT-5 series

    API Documentation: https://opencode.ai/docs/zen/
    """

    ZEN_BASE_URL = "https://opencode.ai/zen/v1"
    ZEN_MODELS_URL = "https://opencode.ai/zen/v1/models"

    FREE_MODELS = [
        "minimax-m2.1-free",
        "glm-4.7-free",
        "grok-code",
        "big-pickle",
        "gpt-5-nano",
    ]

    def __init__(self, api_key: str | None = None):
        # Check explicit api_key first, then env var, then settings
        if api_key:
            self.api_key = api_key
        else:
            self.api_key = os.getenv("OPENCODE_ZEN_API_KEY")
            if not self.api_key:
                try:
                    from ...config import get_settings

                    settings = get_settings()
                    self.api_key = settings.opencode_zen_api_key
                except ImportError:
                    self.api_key = None
        self._client: aiohttp.ClientSession | None = None

    def _get_api_key(self) -> str:
        """Get the API key, checking all sources."""
        if self.api_key:
            return self.api_key
        # Try settings one more time
        try:
            from ...config import get_settings

            settings = get_settings()
            if settings.opencode_zen_api_key:
                return settings.opencode_zen_api_key
        except Exception:
            pass
        raise LLMConfigurationError(
            "OpenCode Zen API key not configured. Set OPENCODE_ZEN_API_KEY in .env file.",
            provider=self.name,
        )

    @property
    def name(self) -> str:
        return "opencode-zen"

    @property
    def display_name(self) -> str:
        return "OpenCode Zen"

    async def is_available(self) -> bool:
        """Check if OpenCode Zen is available."""
        try:
            api_key = self._get_api_key()
            return bool(api_key)
        except LLMConfigurationError:
            return False

    def _get_client(self) -> aiohttp.ClientSession:
        """Get or create the HTTP client."""
        api_key = self._get_api_key()
        if not self._client:
            self._client = aiohttp.ClientSession(headers={"Authorization": f"Bearer {api_key}"})
        return self._client

    def _get_endpoint(self, model: str) -> str:
        """Get the appropriate endpoint for a model.

        Anthropic models use /messages, OpenAI-compatible use /chat/completions.
        """
        # Use chat/completions for all models to avoid 500 errors
        return f"{self.ZEN_BASE_URL}/chat/completions"

    async def generate(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> str:
        """Generate a completion using OpenCode Zen."""
        client = self._get_client()
        endpoint = self._get_endpoint(model)

        if model.startswith("claude-") or model.startswith("minimax"):
            return await self._generate_anthropic(
                client, endpoint, model, prompt, system_prompt, temperature, max_tokens
            )
        return await self._generate_openai_compatible(
            client, endpoint, model, prompt, system_prompt, temperature, max_tokens
        )

    async def _generate_anthropic(
        self,
        client: aiohttp.ClientSession,
        endpoint: str,
        model: str,
        prompt: str,
        system_prompt: str | None,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Generate using Anthropic-compatible /messages endpoint."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        body = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        if temperature:
            body["temperature"] = temperature

        try:
            async with client.post(endpoint, json=body) as resp:
                if resp.status != 200:
                    error = await resp.text()
                    raise LLMGenerationError(
                        f"OpenCode Zen API error (status {resp.status}): {error}",
                        provider=self.name,
                    )
                data = await resp.json()
                # Handle different response formats
                if "content" in data:
                    content = data["content"]
                    if isinstance(content, list) and len(content) > 0:
                        return content[0].get("text", "")
                    elif isinstance(content, dict):
                        return content.get("text", "")
                return ""
        except Exception as e:
            if isinstance(e, LLMGenerationError):
                raise
            raise LLMGenerationError(
                f"OpenCode Zen generation failed: {e}",
                provider=self.name,
            ) from e

    async def _generate_openai_compatible(
        self,
        client: aiohttp.ClientSession,
        endpoint: str,
        model: str,
        prompt: str,
        system_prompt: str | None,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Generate using OpenAI-compatible /chat/completions endpoint."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        body = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        if temperature:
            body["temperature"] = temperature

        try:
            async with client.post(endpoint, json=body) as resp:
                if resp.status != 200:
                    error = await resp.text()
                    raise LLMGenerationError(
                        f"OpenCode Zen API error (status {resp.status}): {error}",
                        provider=self.name,
                    )
                data = await resp.json()
                choices = data.get("choices", [])
                if choices and len(choices) > 0:
                    message = choices[0].get("message", {})
                    return message.get("content", "")
                return ""
        except Exception as e:
            if isinstance(e, LLMGenerationError):
                raise
            raise LLMGenerationError(
                f"OpenCode Zen generation failed: {e}",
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
        """Stream a completion from OpenCode Zen."""
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        endpoint = self._get_endpoint(model)

        body = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }

        try:
            async with client.post(endpoint, json=body) as resp:
                if resp.status != 200:
                    error = await resp.text()
                    raise LLMGenerationError(
                        f"OpenCode Zen streaming error (status {resp.status}): {error}",
                        provider=self.name,
                    )
                async for line in resp.content:
                    line = line.decode("utf-8").strip()
                    if line.startswith("data: "):
                        data = json.loads(line[6:])
                        if "delta" in data:
                            content = data["delta"].get("content") or data["delta"].get("text", "")
                        elif "content" in data:
                            content = data["content"][0].get("text", "") if data["content"] else ""
                        else:
                            content = ""
                        if content:
                            yield content
        except Exception as e:
            if isinstance(e, LLMGenerationError):
                raise
            raise LLMGenerationError(
                f"OpenCode Zen streaming failed: {e}",
                provider=self.name,
            ) from e

    async def list_models(self) -> list[ModelInfo]:
        """Fetch available models from OpenCode Zen API."""
        if not self.api_key:
            return self._get_default_models()

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.ZEN_MODELS_URL) as resp:
                    if resp.status != 200:
                        return self._get_default_models()

                    data = await resp.json()
                    models = []
                    for m in data.get("data", []):
                        model_id = m.get("id", "")
                        is_free = model_id in self.FREE_MODELS or model_id.endswith("-free")

                        models.append(
                            ModelInfo(
                                id=model_id,
                                name=self._format_model_name(model_id),
                                provider=self.name,
                                context_length=200000,
                                cost_per_1k_input=0 if is_free else 1.0,
                                cost_per_1k_output=0 if is_free else 3.0,
                                supports_streaming=True,
                                description="Free model" if is_free else "Paid model",
                            )
                        )
                    return sorted(models, key=lambda x: (not x.name.endswith("(Free)"), x.name))
        except Exception:
            return self._get_default_models()

    def _format_model_name(self, model_id: str) -> str:
        """Format model ID into a human-readable name."""
        name = model_id.replace("-", " ").title()

        free_indicators = {
            "minimax-m2.1": "MiniMax M2.1",
            "glm-4.7": "GLM 4.7",
            "grok-code": "Grok Code Fast 1",
            "big-pickle": "Big Pickle",
            "gpt-5-nano": "GPT-5 Nano",
            "gpt-5.2": "GPT-5.2",
            "gpt-5.1": "GPT-5.1",
            "gpt-5": "GPT-5",
            "claude-sonnet": "Claude Sonnet",
            "claude-opus": "Claude Opus",
            "claude-haiku": "Claude Haiku",
        }

        for key, display_name in free_indicators.items():
            if model_id.startswith(key):
                if "free" in model_id or model_id in self.FREE_MODELS:
                    return f"{display_name} (Free)"
                return display_name

        return name

    def _get_default_models(self) -> list[ModelInfo]:
        """Return default models when API is unavailable."""
        return [
            ModelInfo(
                id="minimax-m2.1-free",
                name="MiniMax M2.1 (Free)",
                provider=self.name,
                context_length=200000,
                cost_per_1k_input=0,
                cost_per_1k_output=0,
                supports_streaming=True,
                description="Excellent for analysis and extraction tasks",
            ),
            ModelInfo(
                id="grok-code",
                name="Grok Code Fast 1 (Free)",
                provider=self.name,
                context_length=131072,
                cost_per_1k_input=0,
                cost_per_1k_output=0,
                supports_streaming=True,
                description="Fast coding model by xAI",
            ),
            ModelInfo(
                id="glm-4.7-free",
                name="GLM 4.7 (Free)",
                provider=self.name,
                context_length=131072,
                cost_per_1k_input=0,
                cost_per_1k_output=0,
                supports_streaming=True,
                description="GLM 4.7 by Zhipu AI",
            ),
            ModelInfo(
                id="big-pickle",
                name="Big Pickle (Free)",
                provider=self.name,
                context_length=131072,
                cost_per_1k_input=0,
                cost_per_1k_output=0,
                supports_streaming=True,
                description="Stealth model, currently free",
            ),
            ModelInfo(
                id="claude-sonnet-4-5",
                name="Claude Sonnet 4.5",
                provider=self.name,
                context_length=200000,
                cost_per_1k_input=3.00,
                cost_per_1k_output=15.00,
                supports_streaming=True,
                description="Excellent for complex reasoning",
            ),
            ModelInfo(
                id="claude-opus-4-5",
                name="Claude Opus 4.5",
                provider=self.name,
                context_length=200000,
                cost_per_1k_input=5.00,
                cost_per_1k_output=25.00,
                supports_streaming=True,
                description="Most capable Claude model",
            ),
            ModelInfo(
                id="gpt-5",
                name="GPT-5",
                provider=self.name,
                context_length=200000,
                cost_per_1k_input=1.07,
                cost_per_1k_output=8.50,
                supports_streaming=True,
                description="OpenAI's latest model",
            ),
        ]

    async def is_available(self) -> bool:
        """Check if OpenCode Zen is available."""
        if not self.api_key:
            return False
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    self.ZEN_MODELS_URL, headers={"Authorization": f"Bearer {self.api_key}"}
                ) as resp:
                    return resp.status == 200
        except Exception:
            return False

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client:
            await self._client.close()
            self._client = None
