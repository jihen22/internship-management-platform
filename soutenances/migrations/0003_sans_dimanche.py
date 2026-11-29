"""Remove the empty Sunday slots: no defense takes place on Sunday.

Slots that already hold a defense are kept (the defense stays in the history).
"""

from django.db import migrations
from django.utils import timezone


def supprimer_creneaux_du_dimanche(apps, schema_editor):
    Creneau = apps.get_model('soutenances', 'Creneau')
    Soutenance = apps.get_model('soutenances', 'Soutenance')
    occupes = set(Soutenance.objects.values_list('creneau_id', flat=True))
    a_supprimer = [
        c.pk for c in Creneau.objects.all()
        if c.pk not in occupes and timezone.localtime(c.debut).weekday() == 6
    ]
    Creneau.objects.filter(pk__in=a_supprimer).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('soutenances', '0002_salles_creneaux'),
    ]

    operations = [
        migrations.RunPython(supprimer_creneaux_du_dimanche, migrations.RunPython.noop),
    ]
