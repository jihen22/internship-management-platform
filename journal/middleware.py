"""Remembers the current request so the journal can record the IP address and the user."""

from contextvars import ContextVar

requete_courante = ContextVar('requete_courante', default=None)


class RequeteCouranteMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        jeton = requete_courante.set(request)
        try:
            return self.get_response(request)
        finally:
            requete_courante.reset(jeton)
