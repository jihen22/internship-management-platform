"""Anonymised, structured data of the internship/PFE process for the models (item 9).

Rules applied to every dataset:

* **pseudonymisation**: people, offers and projects are replaced by a keyed
  hash (HMAC-SHA256 with the server's secret key, 12 characters). The same
  person keeps the same pseudonym across datasets, but it cannot be reversed
  without the key, and it changes with the key;
* **minimisation**: no name, e-mail, phone, address, free text or file;
* **generalisation**: dates become months or durations in days, grades are
  rounded to the half point.

The datasets feed the models of items 26-32 and can be exported as CSV by the
administration (page « Données IA »).
"""

import csv
import hashlib
import hmac
import io

from django.conf import settings
from django.utils import timezone


def pseudonyme(prefixe, identifiant):
    cle = settings.SECRET_KEY.encode('utf-8')
    brut = hmac.new(cle, f'{prefixe}:{identifiant}'.encode('utf-8'), hashlib.sha256).hexdigest()
    return f'{prefixe[0].upper()}-{brut[:12]}'


def _mois(date):
    return date.strftime('%Y-%m') if date else ''


def _jours(debut, fin):
    if not debut or not fin:
        return None
    return max(0, (fin - debut).days)


def _demi(note):
    return round(float(note) * 2) / 2 if note is not None else None


def caracteristiques_projet(projet, maintenant=None):
    """Numbers describing how a PFE project is going (shared with the risk model, item 31)."""
    from pfe.models import Livrable
    maintenant = maintenant or timezone.now()
    livrables = list(projet.livrables.all())
    depots = [l.date_depot for l in livrables]
    corrections = sum(1 for l in livrables if l.status == Livrable.Status.A_CORRIGER)
    valides = sum(1 for l in livrables if l.status == Livrable.Status.VALIDE)
    # .all() so that a prefetch_related('historique') is used (no query per project).
    changements = [h for h in projet.historique.all() if h.nouveau == projet.status]
    en_cours_depuis = max(changements, key=lambda h: h.date) if changements else None
    try:
        eval_stage = projet.evaluation_stage
    except Exception:  # no evaluation yet
        eval_stage = None
    return {
        'statut': projet.status,
        'nb_livrables': len(livrables),
        'nb_valides': valides,
        'nb_a_corriger': corrections,
        'jours_depuis_dernier_depot': _jours(max(depots), maintenant) if depots else None,
        'jours_depuis_creation': _jours(projet.date_creation, maintenant),
        'jours_dans_statut': _jours(en_cours_depuis.date if en_cours_depuis else projet.date_creation, maintenant),
        'a_encadrant': projet.encadrant_acad_id is not None,
        'note_stage': _demi(eval_stage.note) if eval_stage else None,
    }


def jeu_candidatures():
    """One row per application: what the matching models learn from."""
    from candidatures.models import Candidature
    from .models import ResultatIA, Vecteur
    scores = {}
    for r in ResultatIA.objects.filter(type=ResultatIA.Type.CLASSEMENT).order_by('date'):
        scores[r.sujet_id] = r.score  # latest wins
    nb_cv = {v.cible_id: len(v.competences) for v in Vecteur.objects.filter(cible_type=Vecteur.Cible.CANDIDATURE)}
    lignes = []
    for c in Candidature.objects.select_related('offre', 'etudiant__profil_etudiant').order_by('pk'):
        profil = getattr(c.etudiant, 'profil_etudiant', None)
        lignes.append({
            'candidature': pseudonyme('candidature', c.pk),
            'etudiant': pseudonyme('etudiant', c.etudiant_id),
            'offre': pseudonyme('offre', c.offre_id),
            'domaine_offre': c.offre.domaine,
            'type_offre': c.offre.type,
            'niveau': profil.niveau if profil else '',
            'nb_competences_profil': len(profil.competences_list) if profil else 0,
            'nb_competences_cv': nb_cv.get(c.pk),
            'nb_competences_offre': len(c.offre.liste_competences),
            'score_pertinence': scores.get(c.pk),
            'mois_candidature': _mois(c.date_candidature),
            'jours_apres_publication': _jours(c.offre.date_publication, c.date_candidature),
            'statut': c.status,
        })
    return lignes


def jeu_projets(maintenant=None):
    """One row per PFE project: what the risk model learns from (item 31)."""
    from pfe.models import ProjetPFE
    lignes = []
    projets = ProjetPFE.objects.select_related('evaluation_stage', 'soutenance').prefetch_related(
        'livrables', 'historique', 'soutenance__notes')
    for p in projets.order_by('pk'):
        ligne = {'projet': pseudonyme('projet', p.pk), 'etudiant': pseudonyme('etudiant', p.etudiant_id),
                 'domaine': p.domaine, 'mois_creation': _mois(p.date_creation)}
        ligne.update(caracteristiques_projet(p, maintenant))
        soutenance = getattr(p, 'soutenance', None)
        notes = [n.note for n in soutenance.notes.all()] if soutenance else []
        ligne['note_soutenance'] = _demi(sum(notes) / len(notes)) if notes else None
        lignes.append(ligne)
    return lignes


JEUX = {'candidatures': jeu_candidatures, 'projets': jeu_projets}

# How each dataset is checked (item 34): pseudonymised columns, quasi-identifiers
# (combinations that could single a person out), generalised date, target column.
REGLES = {
    'candidatures': {'identifiants': ['candidature', 'etudiant', 'offre'],
                     'quasi_identifiants': ['domaine_offre', 'niveau', 'mois_candidature'],
                     'date': 'mois_candidature', 'cible': 'statut'},
    'projets': {'identifiants': ['projet', 'etudiant'],
                'quasi_identifiants': ['domaine', 'mois_creation'],
                'date': 'mois_creation', 'cible': 'statut'},
}


class DonneesNonConformes(Exception):
    """The dataset failed a blocking privacy check: it is not exported."""


def preparer(nom):
    """Dataset ``nom`` after generalisation of rare groups, with its quality checks."""
    from .moteur import qualite
    regles = REGLES[nom]
    lignes = qualite.generaliser(JEUX[nom](), regles['quasi_identifiants'], regles['date'])
    checks = qualite.controler(lignes, regles['identifiants'], regles['quasi_identifiants'], regles['cible'])
    return lignes, checks


def en_csv(lignes):
    sortie = io.StringIO()
    if lignes:
        ecrivain = csv.DictWriter(sortie, fieldnames=list(lignes[0].keys()))
        ecrivain.writeheader()
        ecrivain.writerows(lignes)
    return sortie.getvalue()


def en_dataframe(lignes):
    """pandas DataFrame when pandas is installed, else the list of dicts itself."""
    try:
        import pandas as pd
    except ImportError:  # pragma: no cover
        return lignes
    return pd.DataFrame(lignes)


def exporter(nom, auteur=None):
    """Build dataset ``nom``, store it as CSV and record it. Returns the JeuDeDonnees."""
    from django.core.files.base import ContentFile
    from .models import ControleQualite, JeuDeDonnees
    from .moteur import qualite
    lignes, checks = preparer(nom)
    controle = ControleQualite.objects.create(jeu=nom, statut=qualite.statut(checks), verifications=checks,
                                              nb_lignes=len(lignes))
    if controle.statut == qualite.BLOQUANT:
        raise DonneesNonConformes(f'Export « {nom} » refusé : contrôle de confidentialité bloquant.')
    contenu = en_csv(lignes)
    jeu = JeuDeDonnees(nom=nom, nb_lignes=len(lignes), colonnes=list(lignes[0].keys()) if lignes else [],
                       empreinte=hashlib.sha256(contenu.encode('utf-8')).hexdigest(), auteur=auteur)
    jeu.fichier.save(f'{nom}_{timezone.now():%Y%m%d_%H%M%S}.csv', ContentFile(contenu.encode('utf-8')), save=False)
    jeu.save()
    controle.jeu_exporte = jeu
    controle.save(update_fields=['jeu_exporte'])
    return jeu
