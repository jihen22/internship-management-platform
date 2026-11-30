"""``enregistrer()``: add one line to the log of critical actions (item 23).

Called right after an action succeeds. Logging must never break the action itself,
so a failure to write the log is reported to the error log and swallowed.
"""

import logging

from .middleware import requete_courante
from .models import EntreeJournal

logger = logging.getLogger(__name__)


def adresse_ip(request):
    if request is None:
        return None
    transmise = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return (transmise.split(',')[0].strip() or request.META.get('REMOTE_ADDR')) or None


def enregistrer(action, description, objet=None, acteur=None, request=None, **details):
    """Record ``action``; the user and IP come from the current request when not given."""
    request = request or requete_courante.get()
    utilisateur = getattr(request, 'user', None)
    if acteur is None and utilisateur is not None and utilisateur.is_authenticated:
        acteur = utilisateur
    try:
        return EntreeJournal.objects.create(
            acteur=acteur if acteur is not None and acteur.pk else None,
            acteur_nom=(acteur.get_full_name() or acteur.username) if acteur is not None else '',
            acteur_role=getattr(acteur, 'role', '') or '',
            action=action,
            objet_type=str(objet._meta.verbose_name) if objet is not None else '',
            objet_id=getattr(objet, 'pk', None),
            description=description[:300],
            adresse_ip=adresse_ip(request),
            details={cle: str(valeur) for cle, valeur in details.items()},
        )
    except Exception:  # pragma: no cover - the log must never block the action
        logger.exception("Impossible d'écrire dans le journal des actions (%s).", action)
        return None
