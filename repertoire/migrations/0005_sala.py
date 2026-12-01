import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('repertoire', '0004_seans_numer_sali'),
    ]

    operations = [
        migrations.CreateModel(
            name='Sala',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('numer', models.IntegerField(unique=True, verbose_name='numer')),
                ('pojemnosc', models.IntegerField(validators=[django.core.validators.MinValueValidator(1)], verbose_name='pojemność')),
            ],
            options={
                'verbose_name': 'sala',
                'verbose_name_plural': 'sale',
                'ordering': ('numer',),
            },
        ),
        # Tymczasowo null=True. Kolejne migracje przypisują sale i usuwają to ograniczenie.
        migrations.AddField(
            model_name='seans',
            name='sala',
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name='seanse', to='repertoire.sala', verbose_name='sala'),
        ),
    ]
