"""Figures for the admin analytics page (backlog item 35).

Everything here is computed from the platform's own data. Predictive indicators
are an AI feature: :func:`indicateurs_predictifs` is the empty extension point the
``ia`` app will fill (items 31 and 35), as CLAUDE.md requires for mixed items.
"""

from datetime import datetime, time, timedelta

from django.db.models import Avg, Count
from django.db.models.functions import TruncMonth
from django.utils import timezone

from candidatures.models import Candidature
from offres.models import Offre
from pfe.charge import ETATS_ACTIFS, annoter_charge, niveau
from pfe.models import ProjetPFE
from soutenances.models import Soutenance

from .models import Domaine, User

PERIODES = (3, 6, 12)
MOIS_FR = ('janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin',
           'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.')
TRANCHES_NOTES = ((0, 8), (8, 10), (10, 12), (12, 14), (14, 16), (16, 20.01))


def _barres(lignes):
    """Add ``pourcentage`` (bar length relative to the largest value) to each row."""
    maximum = max((ligne['valeur'] for ligne in lignes), default=0)
    for ligne in lignes:
        ligne['pourcentage'] = round(ligne['valeur'] * 100 / maximum) if maximum else 0
    return lignes


def _mois_precedents(nombre, aujourd_hui=None):
    """First day of the ``nombre`` last months, oldest first (current month included)."""
    jour = (aujourd_hui or timezone.localdate()).replace(day=1)
    mois = []
    for _ in range(nombre):
        mois.append(jour)
        jour = (jour - timedelta(days=1)).replace(day=1)
    return list(reversed(mois))


def candidatures_par_mois(nombre=6):
    """Applications per month, with the split by status (shown when a month is selected)."""
    mois = _mois_precedents(nombre)
    debut = timezone.make_aware(datetime.combine(mois[0], time.min))
    comptes = {}
    for ligne in (Candidature.objects.filter(date_candidature__gte=debut)
                  .annotate(mois=TruncMonth('date_candidature'))
                  .values('mois', 'status').annotate(n=Count('pk')).order_by()):
        par_statut = comptes.setdefault(timezone.localtime(ligne['mois']).date(), {})
        par_statut[ligne['status']] = ligne['n']
    lignes = []
    for m in mois:
        par_statut = comptes.get(m, {})
        lignes.append({
            'libelle': f"{MOIS_FR[m.month - 1]} {m:%Y}",
            'code': f"{m:%Y-%m}",
            'valeur': sum(par_statut.values()),
            'details': [{'libelle': s.label, 'code': s.value, 'valeur': par_statut.get(s.value, 0)}
                        for s in Candidature.Status],
        })
    return _barres(lignes)


def pipeline_pfe():
    comptes = dict(ProjetPFE.objects.order_by().values('status').annotate(n=Count('pk')).values_list('status', 'n'))
    return _barres([
        {'libelle': statut.label, 'code': statut.value, 'valeur': comptes.get(statut.value, 0)}
        for statut in ProjetPFE.Status
    ])


def _par_domaine(queryset):
    comptes = dict(queryset.order_by().values('domaine').annotate(n=Count('pk')).values_list('domaine', 'n'))
    lignes = [{'libelle': d.label, 'code': d.value, 'valeur': comptes.get(d.value, 0)} for d in Domaine]
    if comptes.get(''):
        lignes.append({'libelle': 'Non précisé', 'code': '', 'valeur': comptes['']})
    return _barres(lignes)


def projets_par_domaine():
    return _par_domaine(ProjetPFE.objects.all())


def offres_par_domaine():
    return _par_domaine(Offre.objects.filter(status=Offre.Status.PUBLIEE))


def distribution_moyennes():
    moyennes = [
        float(m) for m in Soutenance.objects.annotate(m=Avg('notes__note'))
        .filter(m__isnull=False).values_list('m', flat=True)
    ]
    lignes = []
    for bas, haut in TRANCHES_NOTES:
        borne = 20 if haut > 20 else haut
        lignes.append({
            'libelle': f"{bas:g}–{borne:g}",
            'code': tranche(bas),
            'valeur': sum(1 for m in moyennes if bas <= m < haut),
        })
    return _barres(lignes), moyennes


def tranche(moyenne):
    """Code of the grade band that contains ``moyenne`` (e.g. '14' for 14–16)."""
    for bas, haut in TRANCHES_NOTES:
        if bas <= moyenne < haut:
            return f"{bas:g}"
    return ''


def details_interactifs():
    """Rows behind the charts, so clicking a bar can list what it counts (one query each).

    Display-ready strings only: the page turns them into a list, never into HTML.
    """
    def nom(user):
        return (user.get_full_name() or user.username) if user else ''

    projets = [
        {'titre': p.sujet, 'sous_titre': ' · '.join(filter(None, [
            nom(p.etudiant), f"encadré par {nom(p.encadrant_acad)}" if p.encadrant_acad else 'sans encadrant'])),
         'statut': p.status, 'domaine': p.domaine}
        for p in ProjetPFE.objects.select_related('etudiant', 'encadrant_acad').order_by('sujet')
    ]
    offres = [
        {'titre': o.titre, 'sous_titre': ' · '.join(filter(None, [o.entreprise.nom if o.entreprise else '',
                                                                   o.get_type_display()])),
         'domaine': o.domaine}
        for o in Offre.objects.filter(status=Offre.Status.PUBLIEE)
        .select_related('entreprise').order_by('titre')
    ]
    soutenances = []
    for s in (Soutenance.objects.annotate(m=Avg('notes__note')).filter(m__isnull=False)
              .select_related('projet__etudiant').order_by('-m')):
        moyenne = float(s.m)
        soutenances.append({'titre': nom(s.projet.etudiant), 'sous_titre': s.projet.sujet,
                            'valeur': f"{moyenne:.2f}/20".replace('.', ','), 'tranche': tranche(moyenne)})
    return {'projets': projets, 'offres': offres, 'soutenances': soutenances}


def charge_encadrants():
    encadrants = annoter_charge(
        User.objects.filter(role=User.Role.ENCADRANT_ACAD, is_active=True)
    ).order_by('-charge_active', 'last_name', 'username')
    lignes = []
    for e in encadrants:
        taux = round(e.charge_active * 100 / e.capacite_encadrement) if e.capacite_encadrement else 0
        lignes.append({'encadrant': e, 'actifs': e.charge_active, 'capacite': e.capacite_encadrement,
                       'taux': taux, 'jauge': min(taux, 100), 'niveau': niveau(taux)})
    return lignes


def indicateurs_cles():
    maintenant = timezone.now()
    candidatures = Candidature.objects.all()
    decidees = candidatures.exclude(status=Candidature.Status.EN_ATTENTE).count()
    acceptees = candidatures.filter(status=Candidature.Status.ACCEPTEE).count()
    plus_ancienne = (
        Offre.objects.filter(status=Offre.Status.EN_VALIDATION).order_by('date_creation')
        .values_list('date_creation', flat=True).first()
    )
    _, moyennes = distribution_moyennes()
    return {
        'offres_publiees': Offre.objects.filter(status=Offre.Status.PUBLIEE).count(),
        'candidatures': candidatures.count(),
        'candidatures_30j': candidatures.filter(date_candidature__gte=maintenant - timedelta(days=30)).count(),
        'taux_acceptation': round(acceptees * 100 / decidees) if decidees else None,
        'projets_actifs': ProjetPFE.objects.filter(status__in=ETATS_ACTIFS).count(),
        'projets_en_attente': ProjetPFE.objects.filter(status=ProjetPFE.Status.EN_ATTENTE).count(),
        'soutenances_a_venir': Soutenance.objects.filter(creneau__debut__gte=maintenant).count(),
        'moyenne_generale': round(sum(moyennes) / len(moyennes), 2) if moyennes else None,
        'attente_validation_jours': (maintenant - plus_ancienne).days if plus_ancienne else None,
    }


def indicateurs_predictifs():
    """AI indicators of the analytics page (filled by the ``ia`` app, items 31-32).

    A list of dicts ``{'libelle', 'valeur', 'explication'}``; empty if the AI
    layer is unavailable, so the page never depends on it.
    """
    try:
        from ia.pilotage import indicateurs
        return indicateurs()
    except Exception:
        return []
