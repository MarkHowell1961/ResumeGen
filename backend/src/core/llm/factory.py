import platform
from typing import Literal

from ...models.llm import LLMProvider
from .base import BaseLLMProvider, LLMConfigurationError
from .openrouter import OpenRouterProvider
from .opencode_zen import OpenCodeZenProvider


# Global provider instances (lazy initialized)
_providers: dict[str, BaseLLMProvider] = {}


def get_provider(
    provider_type: LLMProvider | Literal["openrouter", "opencode", "opencode-zen", "claude_code"],
    api_key: str | None = None,
) -> BaseLLMProvider:
    """Get an LLM provider instance.

    Args:
        provider_type: The provider type to get
        api_key: Optional API key (for OpenRouter, OpenCode Zen)

    Returns:
        The provider instance

    Raises:
        LLMConfigurationError: If provider type is unknown
    """
    if isinstance(provider_type, LLMProvider):
        provider_type = provider_type.value

    cache_key = f"{provider_type}:{api_key or 'default'}"
    if cache_key in _providers:
        return _providers[cache_key]

    if provider_type == "openrouter":
        provider = OpenRouterProvider(api_key=api_key)
    elif provider_type == "opencode-zen":
        provider = OpenCodeZenProvider(api_key=api_key)
    else:
        raise LLMConfigurationError(
            f"Unknown LLM provider: {provider_type}",
            provider=provider_type,
        )

    _providers[cache_key] = provider
    return provider


def get_all_providers() -> list[BaseLLMProvider]:
    """Get all available provider instances."""
    return [
        get_provider("openrouter"),
        get_provider("opencode-zen"),
    ]


async def get_available_providers() -> list[dict]:
    """Get information about all providers and their availability.

    Returns:
        List of provider info dicts with availability status
    """
    providers = get_all_providers()
    result = []

    for provider in providers:
        available = await provider.is_available()
        models = await provider.list_models() if available else []

        result.append(
            {
                "id": provider.name,
                "name": provider.display_name,
                "available": available,
                "model_count": len(models),
            }
        )

    return result
