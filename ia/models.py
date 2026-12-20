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
