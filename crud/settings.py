"""
Django settings for the "Plateforme de Gestion des Stages et PFE" project.

Based on the default Django 5 scaffold, customised for the application.
"""

from pathlib import Path

from django.contrib.messages import constants as message_constants

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Deployment settings (item 37): read from environment variables, with safe
# local defaults. See DEPLOY.md for the production values.
from crud import env  # noqa: E402

env.charger_fichier_env(BASE_DIR / '.env')

DEBUG = env.booleen('DJANGO_DEBUG', defaut=True)

_CLE_DEV = 'django-insecure-6zn94z(*qiz$939(z1qx#menqo%2a3$fuxp2bft&jw6bmz6(7r'
SECRET_KEY = env.texte('DJANGO_SECRET_KEY', _CLE_DEV)
if not DEBUG and SECRET_KEY == _CLE_DEV:
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured('DJANGO_SECRET_KEY doit être défini en production (voir DEPLOY.md).')

ALLOWED_HOSTS = env.liste('DJANGO_ALLOWED_HOSTS', ['127.0.0.1', 'localhost', 'testserver'])
CSRF_TRUSTED_ORIGINS = env.liste('DJANGO_CSRF_TRUSTED_ORIGINS')

if not DEBUG:
    # HTTPS everywhere once the site is online.
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = env.booleen('DJANGO_SSL_REDIRECT', defaut=True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(env.texte('DJANGO_HSTS_SECONDS', '3600'))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = 'same-origin'
    X_FRAME_OPTIONS = 'DENY'
    # The site lives on a host subdomain (e.g. *.pythonanywhere.com) that we do
    # not control: HSTS for subdomains and the preload list are not ours to set.
    SILENCED_SYSTEM_CHECKS = ['security.W005', 'security.W021']


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Applications locales
    'accounts',
    'offres',
    'candidatures',
    'pfe',
    'soutenances',
    'notifications',
    'documents',
    'journal',
    'ia',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'journal.middleware.RequeteCouranteMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'crud.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'notifications.context_processors.notifications',
            ],
        },
    },
]

WSGI_APPLICATION = 'crud.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': env.texte('DJANGO_DB_PATH', str(BASE_DIR / 'db.sqlite3')),
        # The AI worker writes at the same time as the web app: wait for the lock.
        'OPTIONS': {'timeout': 20},
    }
}


# Custom user model

AUTH_USER_MODEL = 'accounts.User'


# Authentication redirects

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:dashboard'
LOGOUT_REDIRECT_URL = 'accounts:login'


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'fr-fr'

TIME_ZONE = 'Africa/Tunis'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Uploaded files (student CVs)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'


# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Messages: map Django's levels to Bootstrap contextual classes (used by the
# toast partial in ``templates/partials/_flash_messages.html``).

MESSAGE_TAGS = {
    message_constants.DEBUG: 'secondary',
    message_constants.INFO: 'info',
    message_constants.SUCCESS: 'success',
    message_constants.WARNING: 'warning',
    message_constants.ERROR: 'danger',
}


# Server log: errors go to the console (PythonAnywhere keeps it in error.log).
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'WARNING'},
}


# AI service (items 24 to 34). "thread": background thread (development),
# "worker": separate process `manage.py ia_worker` (production), "sync": at once.
PFE_IA_MODE = env.texte('PFE_IA_MODE', 'thread')
