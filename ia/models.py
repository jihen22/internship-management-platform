"""Storage of the AI service: the task queue (item 24)."""

import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage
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


class ResultatIA(models.Model):
    """One result of a model, with its justification and confidence (item 27).

    A new row is written only when the score or the model changes, so the
    table is also the history of the results and of the models behind them.
    """

    class Type(models.TextChoices):
        COMPATIBILITE = 'COMPATIBILITE', 'Compatibilité CV–offre'
        CLASSEMENT = 'CLASSEMENT', 'Pertinence d’une candidature'
        RECOMMANDATION = 'RECOMMANDATION', 'Recommandation d’offre'
        SIMILARITE = 'SIMILARITE', 'Similarité de rapport'
        RISQUE = 'RISQUE', 'Risque de retard ou de difficulté'
        ANOMALIE = 'ANOMALIE', 'Candidature anormale'

    type = models.CharField('Type', max_length=20, choices=Type.choices, db_index=True)
    sujet_type = models.CharField('Sujet', max_length=20)
    sujet_id = models.PositiveIntegerField('Identifiant du sujet')
    cible_type = models.CharField('Cible', max_length=20, blank=True)
    cible_id = models.PositiveIntegerField('Identifiant de la cible', null=True, blank=True)
    score = models.FloatField('Score', null=True, blank=True)
    confiance = models.PositiveSmallIntegerField('Confiance (0-100)', default=0)
    justification = models.JSONField('Justification', default=list, blank=True)
    details = models.JSONField('Détails', default=dict, blank=True)
    modele = models.CharField('Modèle', max_length=40)
    version = models.CharField('Version du modèle', max_length=60, blank=True)
    version_modele = models.ForeignKey('VersionModele', null=True, blank=True, on_delete=models.PROTECT,
                                       related_name='resultats', verbose_name='Version exacte du modèle')
    date = models.DateTimeField('Calculé le', auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-date', '-id']
        indexes = [models.Index(fields=['type', 'sujet_type', 'sujet_id'])]
        verbose_name = 'résultat IA'
        verbose_name_plural = 'résultats IA'

    def __str__(self):
        return f'{self.get_type_display()} {self.sujet_type} #{self.sujet_id} = {self.score}'

    @property
    def niveau_confiance(self):
        from .moteur.explication import niveau
        return niveau(self.confiance)


class _StockageDonnees(FileSystemStorage):
    """Folder of the datasets, read from the settings at each use."""

    @property
    def base_location(self):
        return str(getattr(settings, 'PFE_IA_DONNEES_DIR', settings.BASE_DIR / 'ia_donnees'))

    @property
    def location(self):
        return os.path.abspath(self.base_location)


def _stockage_donnees():
    """Datasets live outside MEDIA_ROOT: only the admin download view serves them."""
    return _StockageDonnees()


class JeuDeDonnees(models.Model):
    """An anonymised dataset exported for the AI models (item 9)."""

    nom = models.CharField('Jeu de données', max_length=30)
    fichier = models.FileField('Fichier CSV', storage=_stockage_donnees, upload_to='jeux/')
    nb_lignes = models.PositiveIntegerField('Lignes', default=0)
    colonnes = models.JSONField('Colonnes', default=list)
    empreinte = models.CharField('Empreinte SHA-256', max_length=64)
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name='+')
    date = models.DateTimeField('Exporté le', auto_now_add=True)

    class Meta:
        ordering = ['-date']
        verbose_name = 'jeu de données IA'
        verbose_name_plural = 'jeux de données IA'

    def __str__(self):
        return f'{self.nom} ({self.nb_lignes} lignes, {self.date:%d/%m/%Y})'


class VersionModele(models.Model):
    """A model version: name, library version and parameters (item 33).

    Every stored result points to the exact version that produced it, so a
    result can always be explained and compared after a model change.
    """

    type = models.CharField('Usage', max_length=20, choices=ResultatIA.Type.choices)
    nom = models.CharField('Modèle', max_length=40)
    version = models.CharField('Version', max_length=60, blank=True)
    parametres = models.JSONField('Paramètres', default=dict)
    empreinte = models.CharField('Empreinte', max_length=16)
    premiere_utilisation = models.DateTimeField('Première utilisation', auto_now_add=True)
    derniere_utilisation = models.DateTimeField('Dernière utilisation', auto_now=True)

    class Meta:
        ordering = ['-derniere_utilisation']
        constraints = [models.UniqueConstraint(fields=['type', 'empreinte'], name='version_modele_unique')]
        verbose_name = 'version de modèle'
        verbose_name_plural = 'versions de modèles'

    def __str__(self):
        return f'{self.nom} {self.version} [{self.empreinte}]'


class ControleQualite(models.Model):
    """Result of the quality and privacy checks of a dataset (item 34)."""

    class Statut(models.TextChoices):
        OK = 'OK', 'Conforme'
        AVERTISSEMENT = 'AVERTISSEMENT', 'À surveiller'
        BLOQUANT = 'BLOQUANT', 'Bloquant'

    jeu = models.CharField('Jeu de données', max_length=30)
    statut = models.CharField('Statut', max_length=15, choices=Statut.choices)
    verifications = models.JSONField('Vérifications', default=list)
    nb_lignes = models.PositiveIntegerField('Lignes', default=0)
    jeu_exporte = models.ForeignKey(JeuDeDonnees, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='controles')
    date = models.DateTimeField('Contrôlé le', auto_now_add=True)

    class Meta:
        ordering = ['-date']
        verbose_name = 'contrôle qualité IA'
        verbose_name_plural = 'contrôles qualité IA'

    def __str__(self):
        return f'{self.jeu} : {self.get_statut_display()} ({self.date:%d/%m/%Y})'


class TexteLivrable(models.Model):
    """Text extracted once from a deliverable, for the similarity check (item 30)."""

    livrable = models.OneToOneField('pfe.Livrable', on_delete=models.CASCADE, related_name='texte_ia')
    texte = models.TextField('Texte extrait', blank=True)
    nb_mots = models.PositiveIntegerField('Mots', default=0)
    date = models.DateTimeField('Extrait le', auto_now=True)

    class Meta:
        verbose_name = 'texte de livrable'
        verbose_name_plural = 'textes de livrables'


class AlerteAnomalie(models.Model):
    """An application flagged as unusual, waiting for the admin's check (item 32)."""

    class Statut(models.TextChoices):
        A_VERIFIER = 'A_VERIFIER', 'À vérifier'
        FAUSSE_ALERTE = 'FAUSSE_ALERTE', 'Fausse alerte'
        CONFIRMEE = 'CONFIRMEE', 'Anomalie confirmée'

    candidature = models.OneToOneField('candidatures.Candidature', on_delete=models.CASCADE,
                                       related_name='alerte_ia')
    score = models.PositiveSmallIntegerField('Score d’anomalie')
    raisons = models.JSONField('Raisons', default=list)
    statut = models.CharField('Statut', max_length=15, choices=Statut.choices, default=Statut.A_VERIFIER,
                              db_index=True)
    commentaire = models.TextField('Commentaire', blank=True)
    verifie_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='+')
    date = models.DateTimeField('Détectée le', auto_now_add=True)
    date_verification = models.DateTimeField('Vérifiée le', null=True, blank=True)

    class Meta:
        ordering = ['statut', '-score', '-date']
        verbose_name = 'alerte de candidature'
        verbose_name_plural = 'alertes de candidatures'

    def __str__(self):
        return f'Alerte {self.score} — {self.candidature}'
