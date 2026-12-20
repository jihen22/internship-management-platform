"""URL configuration for the Stages & PFE platform."""

from django.conf import settings
from django.contrib import admin
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path, re_path
from django.views.static import serve

from accounts import views as account_views


def sante(request):
    """Health check for the production server (item 37): app and database up."""
    try:
        with connection.cursor() as curseur:
            curseur.execute('SELECT 1')
        base = 'ok'
    except Exception:  # pragma: no cover - only when the database is down
        base = 'erreur'
    statut = 200 if base == 'ok' else 503
    return JsonResponse({'application': 'ok', 'base': base}, status=statut)


def fichier_media(request, path):
    """Uploaded files (CVs, deliverables) are only served to signed-in users."""
    return serve(request, path, document_root=settings.MEDIA_ROOT)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', account_views.home, name='home'),
    path('accounts/', include('accounts.urls')),
    path('offres/', include('offres.urls')),
    path('candidatures/', include('candidatures.urls')),
    path('pfe/', include('pfe.urls')),
    path('soutenances/', include('soutenances.urls')),
    path('notifications/', include('notifications.urls')),
    path('documents/', include('documents.urls')),
    path('journal/', include('journal.urls')),
    path('ia/', include('ia.urls')),
    path('sante/', sante, name='sante'),
    # Uploaded files, development and production alike: sign-in required.
    re_path(r'^media/(?P<path>.*)$', login_required(fichier_media), name='media'),
]
