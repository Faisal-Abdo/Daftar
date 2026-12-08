import re

from django import template
from django.templatetags.static import static
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

register = template.Library()


def symbol():
    return format_html('<span class="rial-symbol" role="img" aria-label="Omani rials" style="--rial-icon: url(\'{}\')"></span>', static('registration/images/omani-rial.svg'))


@register.simple_tag
def rial():
    return symbol()


@register.filter
def rial_text(value):
    text = str(conditional_escape(value))
    icon = str(symbol())
    text = re.sub(r'([+−-]?[\d,]+(?:\.\d+)?)\s+OMR\b', lambda m: icon + ' ' + m.group(1), text)
    return mark_safe(re.sub(r'\bOMR\b', lambda m: icon, text))
