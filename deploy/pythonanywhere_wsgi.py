"""WSGI file for PythonAnywhere (copy its content into the WSGI file of the
"Web" tab). Replace VOTRE_COMPTE with the account name. See DEPLOY.md."""

import os
import sys

PROJET = '/home/VOTRE_COMPTE/crud'
if PROJET not in sys.path:
    sys.path.insert(0, PROJET)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'crud.settings')
# Production values are read from PROJET/.env (see deploy/env.example).

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
