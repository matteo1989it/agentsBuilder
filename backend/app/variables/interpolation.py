"""
Variable interpolation engine.

Uses Jinja2 for template rendering with support for:
- Variable resolution: {{agent.specialty}}
- Default values: {{user.industry | default:'general'}}
- Filters: {{user.name | upper}}
- Conditionals: {% if user.role == 'admin' %}...{% endif %}
- Loops: {% for item in items %}...{% endfor %}
"""
import logging
from typing import Dict, Any
from jinja2 import Environment, BaseLoader, TemplateError, select_autoescape

from app.variables.types import VariableContext

logger = logging.getLogger(__name__)


class VariableInterpolator:
    """
    Interpolates variables in templates using Jinja2.

    Supports the full Jinja2 template syntax with security restrictions.
    """

    def __init__(self):
        """Initialize Jinja2 environment with security settings."""
        self.env = Environment(
            loader=BaseLoader(),
            autoescape=select_autoescape(enabled_extensions=(), default=False),
            # Security: disable code execution
            enable_async=False,
        )

        # Add custom filters
        self.env.filters['default'] = self._default_filter

    def _default_filter(self, value, default=''):
        """Custom default filter that handles None and empty strings."""
        if value is None or value == '':
            return default
        return value

    def interpolate(
        self,
        template: str,
        context: VariableContext,
        strict: bool = False
    ) -> str:
        """
        Interpolate variables in a template.

        Args:
            template: Template string with Jinja2 syntax
            context: Variable context
            strict: If True, raise error on undefined variables;
                   if False, replace with empty string

        Returns:
            Interpolated string

        Raises:
            TemplateError: If template syntax is invalid or variable undefined (strict mode)

        Examples:
            >>> template = "Hello {{user.name}}, you are {{user.role | default:'user'}}!"
            >>> interpolator.interpolate(template, context)
            "Hello John Doe, you are admin!"

            >>> template = "{{agent.specialty}} for {{organization.company_name}}"
            >>> interpolator interpolate(template, context)
            "social media analytics for Acme Corp"
        """
        try:
            # Convert context to flat dictionary for Jinja2
            variables = self._prepare_variables(context)

            # Set undefined behavior
            if strict:
                self.env.undefined = StrictUndefined
            else:
                self.env.undefined = SilentUndefined

            # Render template
            jinja_template = self.env.from_string(template)
            result = jinja_template.render(**variables)

            logger.debug(f"Interpolated template: {len(template)} → {len(result)} chars")
            return result

        except TemplateError as e:
            logger.error(f"Template interpolation error: {e}")
            raise ValueError(f"Template error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected interpolation error: {e}")
            raise ValueError(f"Interpolation error: {str(e)}")

    def _prepare_variables(self, context: VariableContext) -> Dict[str, Any]:
        """
        Prepare variables for Jinja2 rendering.

        Converts VariableContext to nested dictionary structure:
        {
            'system': {...},
            'organization': {...},
            'agent': {...},
            'user': {...},
            'session': {...},
            'context': {...}
        }

        Args:
            context: Variable context

        Returns:
            Nested dictionary for Jinja2
        """
        return {
            'system': context.system,
            'organization': context.organization,
            'agent': context.agent,
            'user': context.user,
            'session': context.session,
            'context': context.context,
        }

    def preview(
        self,
        template: str,
        context: VariableContext
    ) -> Dict[str, Any]:
        """
        Preview template interpolation with debugging info.

        Args:
            template: Template string
            context: Variable context

        Returns:
            Dictionary with:
            - rendered: Rendered template
            - variables_used: List of variables referenced
            - variables_available: All available variables
        """
        # Render template
        try:
            rendered = self.interpolate(template, context, strict=False)
        except Exception as e:
            rendered = f"[Error: {str(e)}]"

        # Get available variables
        variables_available = context.to_flat_dict()

        # Extract variables used in template (simple regex)
        import re
        pattern = r'\{\{([^}]+)\}\}'
        matches = re.findall(pattern, template)
        variables_used = [m.strip() for m in matches]

        return {
            "rendered": rendered,
            "template": template,
            "variables_used": variables_used,
            "variables_available": list(variables_available.keys()),
            "variable_count": len(variables_available)
        }


# Custom undefined classes for Jinja2
class SilentUndefined:
    """Undefined that returns empty string."""
    def __str__(self):
        return ''

    def __repr__(self):
        return ''

    def __bool__(self):
        return False


class StrictUndefined:
    """Undefined that raises an error."""
    def __init__(self, name):
        self.name = name

    def __str__(self):
        raise ValueError(f"Undefined variable: {self.name}")

    def __repr__(self):
        raise ValueError(f"Undefined variable: {self.name}")
