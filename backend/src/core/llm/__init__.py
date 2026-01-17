import platform

from .base import (
    BaseLLMProvider,
    LLMError,
    LLMConfigurationError,
    LLMGenerationError,
    LLMModelNotFoundError,
)
from .openrouter import OpenRouterProvider
from .opencode_zen import OpenCodeZenProvider
from .factory import get_provider, get_all_providers, get_available_providers

_IS_WINDOWS = platform.system() == "Windows"

if not _IS_WINDOWS:
    from .opencode import OpenCodeProvider
    from .claude_code import ClaudeCodeProvider

    __all__ = [
        "BaseLLMProvider",
        "LLMError",
        "LLMConfigurationError",
        "LLMGenerationError",
        "LLMModelNotFoundError",
        "OpenRouterProvider",
        "OpenCodeProvider",
        "OpenCodeZenProvider",
        "ClaudeCodeProvider",
        "get_provider",
        "get_all_providers",
        "get_available_providers",
    ]
else:
    __all__ = [
        "BaseLLMProvider",
        "LLMError",
        "LLMConfigurationError",
        "LLMGenerationError",
        "LLMModelNotFoundError",
        "OpenRouterProvider",
        "OpenCodeZenProvider",
        "get_provider",
        "get_all_providers",
        "get_available_providers",
    ]
