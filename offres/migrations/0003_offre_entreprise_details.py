"""Offers get their host company and the details of the new offer wizard.

Existing offers take the company of the supervisor who published them.
"""

import django.db.models.deletion
from django.db import migrations, models

NIVEAUX = [
    ('1re année cycle ingénieur', '1re année cycle ingénieur'),
    ('2e année cycle ingénieur', '2e année cycle ingénieur'),
    ('3e année cycle ingénieur', '3e année cycle ingénieur'),
]


def entreprise_du_publieur(apps, schema_editor):
    Offre = apps.get_model('offres', 'Offre')
    Profil = apps.get_model('accounts', 'ProfilEncadrantPro')
    entreprises = dict(Profil.objects.exclude(entreprise=None).values_list('user_id', 'entreprise_id'))
    for offre in Offre.objects.filter(entreprise=None):
        if offre.encadrant_pro_id in entreprises:
            offre.entreprise_id = entreprises[offre.encadrant_pro_id]
            offre.save(update_fields=['entreprise'])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0010_entreprise'),
        ('offres', '0002_offre_domaine'),
    ]

    operations = [
        migrations.AddField(
            model_name='offre',
            name='entreprise',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    related_name='offres', to='accounts.entreprise',
                                    verbose_name="Entreprise d'accueil"),
        ),
        migrations.AlterField(
            model_name='offre',
            name='description',
            field=models.TextField(help_text='Le contexte du projet et ses objectifs.', verbose_name='Description'),
        ),
        migrations.AddField(
            model_name='offre',
            name='missions',
            field=models.TextField(blank=True, help_text="Une mission par ligne : elles s'affichent en liste sur l'offre.",
                                   verbose_name='Missions principales'),
        ),
        migrations.AddField(
            model_name='offre',
            name='profil_recherche',
            field=models.TextField(blank=True, verbose_name='Profil recherché'),
        ),
        migrations.AddField(
            model_name='offre',
            name='niveau_requis',
            field=models.CharField(blank=True, choices=NIVEAUX, max_length=100, verbose_name='Niveau requis'),
        ),
        migrations.AddField(
            model_name='offre',
            name='date_debut',
            field=models.DateField(blank=True, null=True, verbose_name='Date de début souhaitée'),
        ),
        migrations.AddField(
            model_name='offre',
            name='nombre_postes',
            field=models.PositiveSmallIntegerField(default=1, verbose_name='Nombre de stagiaires'),
        ),
        migrations.AddField(
            model_name='offre',
            name='modalite',
            field=models.CharField(choices=[('PRESENTIEL', 'Sur site'), ('HYBRIDE', 'Hybride'),
                                            ('DISTANCIEL', 'À distance')],
                                   default='PRESENTIEL', max_length=20, verbose_name='Modalité'),
        ),
        migrations.AddField(
            model_name='offre',
            name='lieu',
            field=models.CharField(blank=True, help_text="Par défaut, la ville de l'entreprise.", max_length=120,
                                   verbose_name='Lieu'),
        ),
        migrations.AddField(
            model_name='offre',
            name='gratification',
            field=models.PositiveIntegerField(blank=True, help_text="Laissez vide si le stage n'est pas rémunéré.",
                                              null=True, verbose_name='Gratification mensuelle (DT)'),
        ),
        migrations.AddField(
            model_name='offre',
            name='date_limite',
            field=models.DateField(blank=True, null=True, verbose_name='Date limite de candidature'),
        ),
        migrations.RunPython(entreprise_du_publieur, migrations.RunPython.noop),
    ]
