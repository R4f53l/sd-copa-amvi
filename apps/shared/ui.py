"""
Recursos de template compartilhados por todas as páginas (registrados em ``TEMPLATES``).

``{% icon "ball" %}`` desenha um símbolo do sprite em
``templates/includes/icons.svg``. Os ícones são decorativos por padrão; informe
``label`` quando o ícone tiver significado por si só.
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
