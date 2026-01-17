import asyncio
import json
import shutil
from typing import AsyncIterator

from ...models.llm import ModelInfo
from .base import BaseLLMProvider, LLMConfigurationError, LLMGenerationError


class OpenCodeProvider(BaseLLMProvider):
    """OpenCode CLI LLM provider."""

    def __init__(self):
        self._opencode_path: str | None = None
        self._cached_models: list[ModelInfo] | None = None

    @property
    def name(self) -> str:
        return "opencode"

    @property
    def display_name(self) -> str:
        return "OpenCode CLI"

    def _find_opencode(self) -> str:
        """Find the opencode executable."""
        if self._opencode_path:
            return self._opencode_path

        # Try to find opencode in PATH
        opencode_path = shutil.which("opencode")
        if opencode_path:
            self._opencode_path = opencode_path
            return opencode_path

        raise LLMConfigurationError(
            "OpenCode CLI not found. Install it or add to PATH.",
            provider=self.name,
        )

    async def generate(
        self,
        prompt: str,
        model: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> str:
        """Generate a completion using OpenCode CLI."""
        opencode = self._find_opencode()

        # Build command
        cmd = [opencode, "--print", "--model", model]

        if system_prompt:
            cmd.extend(["--system-prompt", system_prompt])

        # Add the prompt as the message
        cmd.append(prompt)

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()

            if proc.returncode != 0:
                error_msg = stderr.decode().strip() if stderr else "Unknown error"
                raise LLMGenerationError(
                    f"OpenCode generation failed: {error_msg}",
                    provider=self.name,
                )

            return stdout.decode().strip()
        except FileNotFoundError as e:
            raise LLMConfigurationError(
                "OpenCode CLI not found",
                provider=self.name,
            ) from e
        except Exception as e:
            if isinstance(e, (LLMGenerationError, LLMConfigurationError)):
                raise
            raise LLMGenerationError(
                f"OpenCode generation failed: {e}",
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
        """Stream not directly supported - yield full response."""
        response = await self.generate(
            prompt=prompt,
            model=model,
            system_prompt=system_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        yield response

    async def list_models(self) -> list[ModelInfo]:
        """List available models from OpenCode CLI."""
        if self._cached_models:
            return self._cached_models

        try:
            opencode = self._find_opencode()

            # Try to get models from opencode
            try:
                proc = await asyncio.create_subprocess_exec(
                    opencode,
                    "models",
                    "--json",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await proc.communicate()
            except NotImplementedError:
                # subprocess not supported on this platform
                return self._get_default_models()

            if proc.returncode == 0 and stdout:
                try:
                    data = json.loads(stdout.decode())
                    models = []
                    for m in data:
                        models.append(
                            ModelInfo(
                                id=m.get("id", m.get("name", "")),
                                name=m.get("name", m.get("id", "")),
                                provider="opencode",
                                context_length=m.get("context_length", 128000),
                                supports_streaming=False,
                                description=m.get("description"),
                            )
                        )
                    self._cached_models = models
                    return models
                except json.JSONDecodeError:
                    pass

            # Fallback to default models
            return self._get_default_models()

        except LLMConfigurationError:
            return self._get_default_models()

    def _get_default_models(self) -> list[ModelInfo]:
        """Return default models when CLI query fails."""
        return [
            ModelInfo(
                id="claude-sonnet-4-20250514",
                name="Claude Sonnet 4",
                provider="opencode",
                context_length=200000,
                supports_streaming=False,
            ),
            ModelInfo(
                id="claude-3-5-sonnet-20241022",
                name="Claude 3.5 Sonnet",
                provider="opencode",
                context_length=200000,
                supports_streaming=False,
            ),
            ModelInfo(
                id="gpt-4o",
                name="GPT-4o",
                provider="opencode",
                context_length=128000,
                supports_streaming=False,
            ),
            ModelInfo(
                id="gpt-4o-mini",
                name="GPT-4o Mini",
                provider="opencode",
                context_length=128000,
                supports_streaming=False,
            ),
            ModelInfo(
                id="gemini-1.5-pro",
                name="Gemini 1.5 Pro",
                provider="opencode",
                context_length=1000000,
                supports_streaming=False,
            ),
            ModelInfo(
                id="gemini-1.5-flash",
                name="Gemini 1.5 Flash",
                provider="opencode",
                context_length=1000000,
                supports_streaming=False,
            ),
        ]

    async def is_available(self) -> bool:
        """Check if OpenCode CLI is available."""
        try:
            self._find_opencode()
            return True
        except LLMConfigurationError:
            return False
