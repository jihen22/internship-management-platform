"""Storage of the AI service: the task queue (item 24)."""

from django.conf import settings
from django.db import models


class TacheIA(models.Model):
    """One unit of AI work, queued by the web app and run by the AI worker.

    The web request only writes this row and returns at once: the model runs
    later (worker process ``manage.py ia_worker``, or a background thread in
    development), so a slow or missing model never slows a page.
    """

    class Statut(models.TextChoices):
        EN_ATTENTE = 'EN_ATTENTE', 'En attente'
        EN_COURS = 'EN_COURS', 'En cours'
        TERMINEE = 'TERMINEE', 'Terminée'
        ECHEC = 'ECHEC', 'Échec'

    type = models.CharField('Type', max_length=50, db_index=True)
    parametres = models.JSONField('Paramètres', default=dict, blank=True)
    cle = models.CharField('Clé de déduplication', max_length=150, blank=True, db_index=True)
    statut = models.CharField('Statut', max_length=12, choices=Statut.choices,
                              default=Statut.EN_ATTENTE, db_index=True)
    resultat = models.JSONField('Résultat', null=True, blank=True)
    erreur = models.TextField('Erreur', blank=True)
    tentatives = models.PositiveSmallIntegerField('Tentatives', default=0)
    demandeur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                  on_delete=models.SET_NULL, related_name='taches_ia')
    date_creation = models.DateTimeField('Créée le', auto_now_add=True)
    date_debut = models.DateTimeField('Début', null=True, blank=True)
    date_fin = models.DateTimeField('Fin', null=True, blank=True)

    class Meta:
        ordering = ['-date_creation']
        verbose_name = 'tâche IA'
        verbose_name_plural = 'tâches IA'

    def __str__(self):
        return f'{self.type} #{self.pk} ({self.get_statut_display()})'

    @property
    def duree_ms(self):
        if self.date_debut and self.date_fin:
            return int((self.date_fin - self.date_debut).total_seconds() * 1000)
        return None

    @property
    def terminee(self):
        return self.statut in (self.Statut.TERMINEE, self.Statut.ECHEC)


class Vecteur(models.Model):
    """Embedding and extracted skills of an offer, an application (CV) or a student (item 25)."""

    class Cible(models.TextChoices):
        OFFRE = 'OFFRE', 'Offre'
        CANDIDATURE = 'CANDIDATURE', 'Candidature (CV)'
        ETUDIANT = 'ETUDIANT', 'Profil étudiant'

    cible_type = models.CharField('Type', max_length=12, choices=Cible.choices)
    cible_id = models.PositiveIntegerField('Identifiant')
    backend = models.CharField('Modèle de vecteurs', max_length=30)
    backend_version = models.CharField('Version du modèle', max_length=60, blank=True)
    vecteur = models.JSONField('Vecteur', default=dict)
    competences = models.JSONField('Compétences extraites', default=list, blank=True)
    nb_caracteres = models.PositiveIntegerField('Longueur du texte', default=0)
    empreinte = models.CharField('Empreinte du texte', max_length=64)
    date_maj = models.DateTimeField('Mis à jour', auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['cible_type', 'cible_id'], name='vecteur_unique_cible')]
        verbose_name = 'vecteur IA'
        verbose_name_plural = 'vecteurs IA'

    def __str__(self):
        return f'{self.get_cible_type_display()} #{self.cible_id} ({self.backend})'

    @property
    def noms_competences(self):
        return [c[0] if isinstance(c, (list, tuple)) else c for c in self.competences]
