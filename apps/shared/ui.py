"""
Template builtins shared by every page (registered in ``TEMPLATES``).

``{% icon "ball" %}`` draws a symbol from the inline sprite in
``templates/includes/icons.svg``. Icons are decorative by default; pass
``label`` when the icon carries meaning on its own.
"""

from django import template
from django.utils.html import format_html

register = template.Library()


@register.simple_tag
def icon(name, css_class="", label=""):
    classes = f"icon {css_class}".strip()
    if label:
        return format_html(
            '<svg class="{}" role="img" aria-label="{}">'
            '<use href="#i-{}"></use></svg>',
            classes,
            label,
            name,
        )
    return format_html(
        '<svg class="{}" aria-hidden="true" focusable="false">'
        '<use href="#i-{}"></use></svg>',
        classes,
        name,
    )
