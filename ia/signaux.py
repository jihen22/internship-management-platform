"""Re-index an object for the AI when its text changes (item 25)."""

from django.db.models.signals import post_save
from django.dispatch import receiver

from accounts.models import ProfilEtudiant
from candidatures.models import Candidature
from offres.models import Offre
from pfe.models import EvaluationStage, Livrable, ProjetPFE
from soutenances.models import NoteSoutenance

from . import file


def _soumettre(type_tache, **parametres):
    try:
        cle = type_tache + ':' + ':'.join(str(v) for v in parametres.values())
        file.soumettre(type_tache, parametres, cle=cle)
    except Exception:  # pragma: no cover - the AI never blocks a save
        pass


@receiver(post_save, sender=Offre, dispatch_uid='ia_offre')
def offre_modifiee(sender, instance, raw=False, **kwargs):
    if not raw:
        _soumettre('indexer_offre', offre_id=instance.pk)


@receiver(post_save, sender=Candidature, dispatch_uid='ia_candidature')
def candidature_modifiee(sender, instance, raw=False, created=False, **kwargs):
    if not raw and created:
        _soumettre('indexer_candidature', candidature_id=instance.pk)


@receiver(post_save, sender=ProfilEtudiant, dispatch_uid='ia_profil')
def profil_modifie(sender, instance, raw=False, **kwargs):
    if not raw:
        _soumettre('indexer_etudiant', user_id=instance.user_id)


@receiver(post_save, sender=Livrable, dispatch_uid='ia_livrable')
def livrable_depose(sender, instance, raw=False, created=False, **kwargs):
    if raw:
        return
    if created and instance.fichier:
        _soumettre('analyser_similarite', livrable_id=instance.pk)
    _soumettre('evaluer_risque', projet_id=instance.projet_id)  # upload or review (item 31)


@receiver(post_save, sender=ProjetPFE, dispatch_uid='ia_projet')
@receiver(post_save, sender=EvaluationStage, dispatch_uid='ia_evaluation')
def projet_modifie(sender, instance, raw=False, **kwargs):
    if not raw:
        _soumettre('evaluer_risque', projet_id=instance.pk if sender is ProjetPFE else instance.projet_id)


@receiver(post_save, sender=NoteSoutenance, dispatch_uid='ia_note')
def note_saisie(sender, instance, raw=False, **kwargs):
    """A new grade is new history for the risk model (item 31): learn again."""
    if not raw:
        _soumettre('entrainer_risque')
