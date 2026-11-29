"""Companies become their own table (shared by supervisors and offers).

Each company supervisor's free-text company (name, sector, city, website,
presentation) becomes an ``Entreprise`` row; supervisors of the same company
(same name, case ignored) share one row. The profile keeps only the job title
and phone number, plus a link to the company.
"""

import django.db.models.deletion
import django.db.models.functions.text
from django.conf import settings
from django.db import migrations, models


def vers_entreprises(apps, schema_editor):
    Entreprise = apps.get_model('accounts', 'Entreprise')
    Profil = apps.get_model('accounts', 'ProfilEncadrantPro')
    for profil in Profil.objects.exclude(entreprise='').order_by('pk'):
        nom = profil.entreprise.strip()
        if not nom:
            continue
        entreprise = Entreprise.objects.filter(nom__iexact=nom).first()
        if entreprise is None:
            entreprise = Entreprise.objects.create(nom=nom, cree_par_id=profil.user_id)
        # The first supervisor who filled a detail in gives it to the company.
        for ancien, nouveau in (('secteur', 'secteur'), ('ville', 'ville'),
                                ('site_web', 'site_web'), ('presentation', 'description')):
            if not getattr(entreprise, nouveau) and getattr(profil, ancien):
                setattr(entreprise, nouveau, getattr(profil, ancien))
        entreprise.save()
        profil.societe = entreprise
        profil.save(update_fields=['societe'])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0009_niveau_cycle_ingenieur'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Entreprise',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom', models.CharField(max_length=150, verbose_name="Nom de l'entreprise")),
                ('secteur', models.CharField(blank=True, max_length=120, verbose_name="Secteur d'activité")),
                ('ville', models.CharField(blank=True, max_length=80, verbose_name='Ville')),
                ('adresse', models.CharField(blank=True, max_length=255, verbose_name='Adresse')),
                ('site_web', models.URLField(blank=True, verbose_name='Site web')),
                ('taille', models.CharField(blank=True, choices=[
                    ('TPE', '1 à 10 salariés'), ('PME', '11 à 50 salariés'), ('ETI', '51 à 250 salariés'),
                    ('GE', '251 à 1 000 salariés'), ('TGE', 'Plus de 1 000 salariés')],
                    max_length=5, verbose_name='Taille')),
                ('description', models.TextField(blank=True, verbose_name="Présentation de l'entreprise")),
                ('date_creation', models.DateTimeField(auto_now_add=True, verbose_name='Date de création')),
                ('cree_par', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                               related_name='+', to=settings.AUTH_USER_MODEL, verbose_name='Créée par')),
            ],
            options={
                'verbose_name': 'entreprise',
                'verbose_name_plural': 'entreprises',
                'ordering': ['nom'],
                'constraints': [models.UniqueConstraint(django.db.models.functions.text.Lower('nom'),
                                                        name='entreprise_nom_unique')],
            },
        ),
        migrations.AddField(
            model_name='profilencadrantpro',
            name='societe',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='encadrants', to='accounts.entreprise', verbose_name='Entreprise'),
        ),
        migrations.RunPython(vers_entreprises, migrations.RunPython.noop),
        migrations.RemoveField(model_name='profilencadrantpro', name='entreprise'),
        migrations.RemoveField(model_name='profilencadrantpro', name='secteur'),
        migrations.RemoveField(model_name='profilencadrantpro', name='ville'),
        migrations.RemoveField(model_name='profilencadrantpro', name='site_web'),
        migrations.RemoveField(model_name='profilencadrantpro', name='presentation'),
        migrations.RenameField(model_name='profilencadrantpro', old_name='societe', new_name='entreprise'),
    ]
