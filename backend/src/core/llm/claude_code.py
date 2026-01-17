import asyncio
import json
import shutil
from typing import AsyncIterator

from ...models.llm import ModelInfo
from .base import BaseLLMProvider, LLMConfigurationError, LLMGenerationError


class ClaudeCodeProvider(BaseLLMProvider):
    """Claude Code CLI LLM provider."""

    def __init__(self):
        self._claude_path: str | None = None
        self._cached_models: list[ModelInfo] | None = None

    @property
    def name(self) -> str:
        return "claude_code"

    @property
    def display_name(self) -> str:
        return "Claude Code CLI"

    def _find_claude(self) -> str:
        """Find the claude executable."""
        if self._claude_path:
            return self._claude_path

        # Try to find claude in PATH
        claude_path = shutil.which("claude")
        if claude_path:
            self._claude_path = claude_path
            return claude_path

        raise LLMConfigurationError(
            "Claude Code CLI not found. Install it or add to PATH.",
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
        """Generate a completion using Claude Code CLI."""
        claude = self._find_claude()

        # Build command - claude uses --print for non-interactive output
        cmd = [claude, "--print", "--model", model]

        if system_prompt:
            cmd.extend(["--system-prompt", system_prompt])

        # Add max tokens
        cmd.extend(["--max-turns", "1"])

        # Add the prompt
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
                    f"Claude Code generation failed: {error_msg}",
                    provider=self.name,
                )

            return stdout.decode().strip()
        except FileNotFoundError as e:
            raise LLMConfigurationError(
                "Claude Code CLI not found",
                provider=self.name,
            ) from e
        except Exception as e:
            if isinstance(e, (LLMGenerationError, LLMConfigurationError)):
                raise
            raise LLMGenerationError(
                f"Claude Code generation failed: {e}",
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
        """List available models from Claude Code CLI."""
        if self._cached_models:
            return self._cached_models

        try:
            claude = self._find_claude()

            # Try to get models from claude - check if there's a models subcommand
            # First try JSON output
            proc = await asyncio.create_subprocess_exec(
                claude,
                "models",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await proc.communicate()

            if proc.returncode == 0 and stdout:
                output = stdout.decode().strip()
                # Try to parse as JSON
                try:
                    data = json.loads(output)
                    models = []
                    for m in data:
                        models.append(
                            ModelInfo(
                                id=m.get("id", m.get("name", "")),
                                name=m.get("name", m.get("id", "")),
                                provider="claude_code",
                                context_length=m.get("context_length", 200000),
                                supports_streaming=False,
                                description=m.get("description"),
                            )
                        )
                    self._cached_models = models
                    return models
                except json.JSONDecodeError:
                    # Try to parse line-by-line
                    models = []
                    for line in output.split("\n"):
                        line = line.strip()
                        if line and not line.startswith("#"):
                            # Extract model ID from line
                            model_id = line.split()[0] if line.split() else line
                            models.append(
                                ModelInfo(
                                    id=model_id,
                                    name=model_id,
                                    provider="claude_code",
                                    context_length=200000,
                                    supports_streaming=False,
                                )
                            )
                    if models:
                        self._cached_models = models
                        return models

            # Fallback to default models
            return self._get_default_models()

        except LLMConfigurationError:
            return self._get_default_models()

    def _get_default_models(self) -> list[ModelInfo]:
        """Return default Claude models when CLI query fails."""
        return [
            ModelInfo(
                id="claude-opus-4-20250514",
                name="Claude Opus 4",
                provider="claude_code",
                context_length=200000,
                supports_streaming=False,
                description="Most capable Claude model",
            ),
            ModelInfo(
                id="claude-sonnet-4-20250514",
                name="Claude Sonnet 4",
                provider="claude_code",
                context_length=200000,
                supports_streaming=False,
                description="Balanced performance and speed",
            ),
            ModelInfo(
                id="claude-3-5-sonnet-20241022",
                name="Claude 3.5 Sonnet",
                provider="claude_code",
                context_length=200000,
                supports_streaming=False,
            ),
            ModelInfo(
                id="claude-3-5-haiku-20241022",
                name="Claude 3.5 Haiku",
                provider="claude_code",
                context_length=200000,
                supports_streaming=False,
                description="Fast and efficient",
            ),
            ModelInfo(
                id="claude-3-opus-20240229",
                name="Claude 3 Opus",
                provider="claude_code",
                context_length=200000,
                supports_streaming=False,
            ),
            ModelInfo(
                id="claude-3-haiku-20240307",
                name="Claude 3 Haiku",
                provider="claude_code",
                context_length=200000,
                supports_streaming=False,
            ),
        ]

    async def is_available(self) -> bool:
        """Check if Claude Code CLI is available."""
        try:
            self._find_claude()
            return True
        except LLMConfigurationError:
            return False
