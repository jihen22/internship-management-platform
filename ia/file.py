"""Asynchronous call of the AI service (item 24).

``soumettre`` is the only entry point the web app uses: it writes a
:class:`~ia.models.TacheIA` row and returns immediately. The task then runs:

* ``PFE_IA_MODE=thread`` (default, development): in a background thread,
  once the web transaction is committed;
* ``PFE_IA_MODE=worker`` (production): in the separate process
  ``python manage.py ia_worker``;
* ``PFE_IA_MODE=sync``: at once, in the same request (scripts, demos).

A failing task is marked « Échec » with the error; it never breaks the page
that asked for it.
"""

import logging
import threading
import traceback

from django.conf import settings
from django.db import close_old_connections, connection, transaction
from django.utils import timezone

from .models import TacheIA

logger = logging.getLogger(__name__)
MAX_TENTATIVES = 3


def mode():
    return getattr(settings, 'PFE_IA_MODE', 'thread')


def soumettre(type_tache, parametres=None, cle='', demandeur=None):
    """Queue ``type_tache``; a task with the same ``cle`` still waiting is reused."""
    from .taches import REGISTRE
    if type_tache not in REGISTRE:
        raise ValueError(f'Tâche IA inconnue : {type_tache}')
    if cle:
        existante = TacheIA.objects.filter(cle=cle, statut=TacheIA.Statut.EN_ATTENTE).first()
        if existante:
            return existante
    tache = TacheIA.objects.create(
        type=type_tache, parametres=parametres or {}, cle=cle[:150],
        demandeur=demandeur if demandeur is not None and demandeur.pk else None,
    )
    m = mode()
    if m == 'sync':
        executer(tache.pk)
        tache.refresh_from_db()
    elif m == 'thread':
        transaction.on_commit(lambda: _lancer_thread(tache.pk))
    return tache


_reveil = threading.Event()
_verrou = threading.Lock()
_fil = None


def _lancer_thread(pk):
    """Wake the single background AI thread of this process (started on first use).

    One thread runs the tasks one after the other, so a burst of saves never
    opens dozens of concurrent writers on SQLite.
    """
    global _fil
    with _verrou:
        if _fil is None or not _fil.is_alive():
            _fil = threading.Thread(target=_boucle, name='ia-worker-thread', daemon=True)
            _fil.start()
    _reveil.set()


def _boucle():
    while True:
        _reveil.wait(timeout=30)
        _reveil.clear()
        try:
            while executer_en_attente(limite=20):
                pass
        except Exception:  # pragma: no cover - keep the thread alive
            logger.exception('Boucle IA interrompue')
        finally:
            connection.close()


def executer(pk):
    """Run one task by id (worker, thread or sync mode). Returns the task."""
    from .taches import REGISTRE
    close_old_connections()
    # Claim the task: only one worker can move it from EN_ATTENTE to EN_COURS.
    pris = TacheIA.objects.filter(pk=pk, statut=TacheIA.Statut.EN_ATTENTE).update(
        statut=TacheIA.Statut.EN_COURS, date_debut=timezone.now())
    tache = TacheIA.objects.get(pk=pk)
    if not pris:
        return tache
    tache.tentatives += 1
    try:
        resultat = REGISTRE[tache.type](**tache.parametres)
        tache.resultat = resultat if resultat is not None else {}
        tache.statut = TacheIA.Statut.TERMINEE
        tache.erreur = ''
    except Exception as exc:  # the AI must never break the platform
        logger.exception('Tâche IA %s #%s en échec', tache.type, pk)
        tache.erreur = f'{type(exc).__name__}: {exc}\n{traceback.format_exc(limit=3)}'[:4000]
        tache.statut = (TacheIA.Statut.EN_ATTENTE if tache.tentatives < MAX_TENTATIVES
                        else TacheIA.Statut.ECHEC)
    tache.date_fin = timezone.now()
    tache.save()
    return tache


def executer_en_attente(limite=50):
    """Run waiting tasks, oldest first. Returns how many were run."""
    faites = 0
    for pk in TacheIA.objects.filter(statut=TacheIA.Statut.EN_ATTENTE).order_by('date_creation') \
            .values_list('pk', flat=True)[:limite]:
        executer(pk)
        faites += 1
    return faites


def reprendre_bloquees(minutes=10):
    """Tasks left « En cours » by a crashed worker go back to the queue."""
    limite = timezone.now() - timezone.timedelta(minutes=minutes)
    return TacheIA.objects.filter(statut=TacheIA.Statut.EN_COURS, date_debut__lt=limite) \
        .update(statut=TacheIA.Statut.EN_ATTENTE)
