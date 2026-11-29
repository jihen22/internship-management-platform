"""Student level becomes a year of the Tek-Up engineering cycle (no more Licence / Master).

Existing free-text levels are converted:
- « Licence … » or a 1st year            → 1re année cycle ingénieur
- « Master 1 » or a 2nd year             → 2e année cycle ingénieur
- anything else that was filled in       → 3e année cycle ingénieur (final year, PFE)
- a student who already has a PFE project is in final year → 3e année cycle ingénieur
"""

from django.db import migrations, models

ING1 = '1re année cycle ingénieur'
ING2 = '2e année cycle ingénieur'
ING3 = '3e année cycle ingénieur'


def vers_cycle_ingenieur(ancien):
    texte = (ancien or '').strip().lower()
    if not texte or texte in (ING1, ING2, ING3):
        return ancien
    if 'licence' in texte or texte.endswith(' 1') and 'master' not in texte:
        return ING1
    if 'master 1' in texte or texte.endswith(' 2') and 'master' not in texte:
        return ING2
    return ING3


def convertir(apps, schema_editor):
    ProfilEtudiant = apps.get_model('accounts', 'ProfilEtudiant')
    ProjetPFE = apps.get_model('pfe', 'ProjetPFE')
    en_pfe = set(ProjetPFE.objects.values_list('etudiant_id', flat=True))
    for profil in ProfilEtudiant.objects.exclude(niveau=''):
        nouveau = ING3 if profil.user_id in en_pfe else vers_cycle_ingenieur(profil.niveau)
        if nouveau != profil.niveau:
            profil.niveau = nouveau
            profil.save(update_fields=['niveau'])


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_user_capacite_encadrement'),
        ('pfe', '0007_espace_de_suivi'),
    ]

    operations = [
        migrations.RunPython(convertir, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='profiletudiant',
            name='niveau',
            field=models.CharField(blank=True, choices=[(ING1, ING1), (ING2, ING2), (ING3, ING3)],
                                   max_length=100, verbose_name='Niveau'),
        ),
    ]
