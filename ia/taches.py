"""Registry of the AI task types the worker can run (item 24 and following).

Each task receives JSON parameters and returns a JSON-serialisable dict.
"""

REGISTRE = {}


def tache(nom):
    def enregistrer(fonction):
        REGISTRE[nom] = fonction
        return fonction
    return enregistrer


@tache('diagnostic')
def diagnostic():
    """Health check of the AI engine: which libraries and models are usable."""
    from .moteur import diagnostic as diag
    return diag()


@tache('indexer_offre')
def indexer_offre(offre_id):
    from offres.models import Offre
    from .indexation import indexer_offre as indexer
    offre = Offre.objects.filter(pk=offre_id).first()
    if offre is None:
        return {'ignore': 'offre supprimée'}
    v = indexer(offre)
    return {'offre': offre_id, 'backend': v.backend, 'competences': v.noms_competences}


@tache('indexer_candidature')
def indexer_candidature(candidature_id):
    from candidatures.models import Candidature
    from .indexation import indexer_candidature as indexer, indexer_etudiant
    c = Candidature.objects.select_related('etudiant').filter(pk=candidature_id).first()
    if c is None:
        return {'ignore': 'candidature supprimée'}
    v = indexer(c)
    indexer_etudiant(c.etudiant)
    from . import file
    file.soumettre('detecter_anomalies', cle='detecter_anomalies')  # item 32
    return {'candidature': candidature_id, 'backend': v.backend, 'competences': v.noms_competences}


@tache('indexer_etudiant')
def indexer_etudiant(user_id):
    from accounts.models import User
    from .indexation import indexer_etudiant as indexer
    user = User.objects.filter(pk=user_id, role=User.Role.ETUDIANT).first()
    if user is None:
        return {'ignore': 'étudiant introuvable'}
    v = indexer(user)
    return {'etudiant': user_id, 'backend': v.backend, 'competences': v.noms_competences}


@tache('indexer_tout')
def indexer_tout():
    from .indexation import indexer_tout as tout
    return tout()


@tache('exporter_donnees')
def exporter_donnees(nom, auteur_id=None):
    from accounts.models import User
    from .donnees import exporter
    jeu = exporter(nom, User.objects.filter(pk=auteur_id).first() if auteur_id else None)
    return {'jeu': jeu.pk, 'nom': nom, 'lignes': jeu.nb_lignes}


@tache('controler_donnees')
def controler_donnees():
    from .qualite import controler_jeux
    return {c.jeu: c.statut for c in controler_jeux()}


@tache('analyser_similarite')
def analyser_similarite(livrable_id):
    from pfe.models import Livrable
    from .similarite import analyser
    livrable = Livrable.objects.filter(pk=livrable_id).first()
    if livrable is None:
        return {'ignore': 'livrable supprimé'}
    r = analyser(livrable)
    return {'livrable': livrable_id, 'score': r.score if r else None}


@tache('entrainer_risque')
def entrainer_risque():
    from .risque import entrainer
    modele = entrainer()
    return {'entraine': modele is not None, 'exemples': getattr(modele, 'nb_exemples', 0)}


@tache('evaluer_risque')
def evaluer_risque(projet_id):
    from pfe.models import ProjetPFE
    from .risque import annoter
    projets = list(ProjetPFE.objects.filter(pk=projet_id).select_related('evaluation_stage')
                   .prefetch_related('livrables', 'historique'))
    if not projets:
        return {'ignore': 'projet supprimé'}
    annoter(projets, journaliser=True)
    r = projets[0].risque
    return {'projet': projet_id, 'score': r['score'] if r else None}


@tache('detecter_anomalies')
def detecter_anomalies():
    from .anomalies import detecter
    return detecter()
