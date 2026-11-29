"""``{% static_v 'css/theme.css' %}``: the static URL plus ``?v=<last change>``.

Browsers cache CSS and JS files; without a version in the URL they keep showing the
old styles after an update until the user forces a reload (Ctrl+F5).
"""

import os

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()


@register.simple_tag
def static_v(path):
    url = static(path)
    fichier = finders.find(path)
    if fichier:
        url += f'?v={int(os.path.getmtime(fichier))}'
    return url
