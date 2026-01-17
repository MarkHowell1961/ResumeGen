from .base import BaseResumeTemplate
from .ats_classic import ATSClassicTemplate

# Template registry
_TEMPLATES: dict[str, type[BaseResumeTemplate]] = {
    "ats_classic": ATSClassicTemplate,
}


def get_template(template_id: str) -> BaseResumeTemplate:
    """Get a template instance by ID.

    Args:
        template_id: The template identifier

    Returns:
        An instance of the requested template

    Raises:
        ValueError: If template_id is not found
    """
    if template_id not in _TEMPLATES:
        available = ", ".join(_TEMPLATES.keys())
        raise ValueError(f"Unknown template: {template_id}. Available: {available}")

    return _TEMPLATES[template_id]()


def list_templates() -> list[dict]:
    """List all available templates.

    Returns:
        List of template metadata dictionaries
    """
    return [_TEMPLATES[tid]().to_dict() for tid in _TEMPLATES]


def get_default_template() -> BaseResumeTemplate:
    """Get the default template.

    Returns:
        The default template instance (ATS Classic)
    """
    return ATSClassicTemplate()


__all__ = [
    "BaseResumeTemplate",
    "ATSClassicTemplate",
    "get_template",
    "list_templates",
    "get_default_template",
]
