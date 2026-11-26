import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('repertoire', '0006_przypisz_sale'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='seans',
            name='repertoire_seans_numer_sali_dozwolony',
        ),
        migrations.RemoveConstraint(
            model_name='seans',
            name='repertoire_seans_ilosc_miejsc_gte_1',
        ),
        migrations.RemoveField(
            model_name='seans',
            name='numer_sali',
        ),
        migrations.RemoveField(
            model_name='seans',
            name='ilosc_miejsc',
        ),
        migrations.AlterField(
            model_name='seans',
            name='sala',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='seanse', to='repertoire.sala', verbose_name='sala'),
        ),
    ]
