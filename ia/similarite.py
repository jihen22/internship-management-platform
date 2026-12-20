"""Similarity of a deliverable with the other students' reports (item 30)."""

from .indexation import lire_fichier
from .models import ResultatIA, TexteLivrable
from .moteur import similarite as moteur
from .moteur.vecteurs import backend_actif
from .resultats import dernier, enregistrer

MAX_CARACTERES = 200000


def texte_de(livrable):
    obj = TexteLivrable.objects.filter(livrable=livrable).first()
    if obj is None:
        texte = lire_fichier(livrable.fichier)[:MAX_CARACTERES]
        obj = TexteLivrable.objects.create(livrable=livrable, texte=texte, nb_mots=len(texte.split()))
    return obj.texte


def corpus(livrable):
    """Latest version of every deliverable of the *other* projects."""
    from pfe.models import Livrable
    autres = (Livrable.objects.dernieres_versions().exclude(projet_id=livrable.projet_id)
              .exclude(fichier='').select_related('projet'))
    return [(a.pk, texte_de(a)) for a in autres]


def analyser(livrable):
    """Compare the deliverable with the corpus and store the result (with its passages)."""
    resultat = moteur.comparer(texte_de(livrable), corpus(livrable))
    justification, confiance = moteur.explication(resultat)
    backend = backend_actif()
    return enregistrer(
        ResultatIA.Type.SIMILARITE, 'LIVRABLE', livrable.pk, resultat['score'], confiance, justification,
        'shingles', f'n={moteur.PARAMETRES["taille_shingle"]}+{backend.nom}',
        details={'sources': resultat['sources'], 'passages': resultat['passages'], 'nb_mots': resultat['nb_mots']})


def resultat_de(livrable):
    return dernier(ResultatIA.Type.SIMILARITE, 'LIVRABLE', livrable.pk)


def niveau(score):
    if score is None:
        return 'secondary'
    return 'danger' if score >= 40 else 'warning' if score >= 15 else 'success'
