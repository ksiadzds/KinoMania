import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0006_english_names'),
        ('repertoire', '0007_usun_numer_sali_i_pojemnosc'),
        # Migracje rezerwacji 0001-0003 odwołują się do starej nazwy modelu
        # (repertoire.seans), więc muszą się wykonać przed zmianą nazwy Seans
        # na Screening (pusta baza, testy).
        ('reservations', '0003_rezerwacja_czas_utworzenia'),
    ]

    operations = [
        # Ograniczenie usuwamy przed zmianą nazwy pola i dodajemy na końcu pod nową nazwą.
        migrations.RemoveConstraint(
            model_name='seans',
            name='repertoire_seans_cena_grosze_gte_0',
        ),
        migrations.RenameModel(old_name='Sala', new_name='Hall'),
        migrations.RenameModel(old_name='Seans', new_name='Screening'),
        migrations.RenameField(model_name='hall', old_name='numer', new_name='number'),
        migrations.RenameField(model_name='hall', old_name='pojemnosc', new_name='capacity'),
        migrations.RenameField(model_name='screening', old_name='czas_rozpoczecia', new_name='start_time'),
        migrations.RenameField(model_name='screening', old_name='sala', new_name='hall'),
        migrations.RenameField(model_name='screening', old_name='cena_grosze', new_name='price_grosze'),
        migrations.AlterModelOptions(
            name='hall',
            options={'ordering': ('number',), 'verbose_name': 'sala', 'verbose_name_plural': 'sale'},
        ),
        migrations.AlterField(
            model_name='screening',
            name='film',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='screenings', to='catalog.film', verbose_name='film'),
        ),
        migrations.AlterField(
            model_name='screening',
            name='hall',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='screenings', to='repertoire.hall', verbose_name='sala'),
        ),
        migrations.AddConstraint(
            model_name='screening',
            constraint=models.CheckConstraint(condition=models.Q(('price_grosze__gte', 0)), name='repertoire_screening_price_grosze_gte_0'),
        ),
    ]
