from enum import Enum

from pydantic import BaseModel, Field


class LLMProvider(str, Enum):
    """Supported LLM providers."""

    OPENROUTER = "openrouter"
    OPENCODE = "opencode"
    OPENCODE_ZEN = "opencode-zen"
    CLAUDE_CODE = "claude_code"


class ModelInfo(BaseModel):
    """Information about an available model."""

    id: str
    name: str
    provider: str
    context_length: int
    cost_per_1k_input: float | None = None
    cost_per_1k_output: float | None = None
    supports_streaming: bool = True
    description: str | None = None


class LLMConfig(BaseModel):
    """Configuration for LLM provider."""

    provider: LLMProvider
    api_key: str | None = None  # Required for OpenRouter
    default_model: str
    temperature: float = 0.7
    max_tokens: int = 4000


class LLMStatus(BaseModel):
    """Status of an LLM provider."""

    provider: LLMProvider
    available: bool
    models: list[ModelInfo] = Field(default_factory=list)
    error: str | None = None


class ChatMessage(BaseModel):
    """A message in the chat history."""

    role: str  # "user", "assistant", "system"
    content: str


class ChatSession(BaseModel):
    """Chat session for iterative refinement."""

    id: str
    variant_id: str
    job_id: str
    messages: list[ChatMessage] = Field(default_factory=list)
    llm_provider: LLMProvider
    model: str
