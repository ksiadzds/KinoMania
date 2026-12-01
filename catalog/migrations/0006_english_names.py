import catalog.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0005_film_czy_archiwum'),
    ]

    operations = [
        migrations.RenameModel(old_name='Aktor', new_name='Actor'),
        migrations.RenameModel(old_name='Rezyser', new_name='Director'),
        migrations.RenameModel(old_name='Gatunek', new_name='Genre'),
        migrations.RenameField(model_name='actor', old_name='imie_nazwisko', new_name='full_name'),
        migrations.RenameField(model_name='actor', old_name='zdjecie', new_name='photo'),
        migrations.RenameField(model_name='director', old_name='imie_nazwisko', new_name='full_name'),
        migrations.RenameField(model_name='director', old_name='zdjecie', new_name='photo'),
        migrations.RenameField(model_name='genre', old_name='nazwa', new_name='name'),
        migrations.RenameField(model_name='film', old_name='tytul', new_name='title'),
        migrations.RenameField(model_name='film', old_name='opis', new_name='description'),
        migrations.RenameField(model_name='film', old_name='data_premiery', new_name='release_date'),
        migrations.RenameField(model_name='film', old_name='czas_trwania_minut', new_name='duration_minutes'),
        migrations.RenameField(model_name='film', old_name='plakat', new_name='poster'),
        migrations.RenameField(model_name='film', old_name='zwiastun_url', new_name='trailer_url'),
        migrations.RenameField(model_name='film', old_name='aktorzy', new_name='actors'),
        migrations.RenameField(model_name='film', old_name='rezyserzy', new_name='directors'),
        migrations.RenameField(model_name='film', old_name='gatunki', new_name='genres'),
        migrations.RenameField(model_name='film', old_name='czy_archiwum', new_name='is_archived'),
        # Nowe katalogi na pliki. Istniejące pliki zachowują stare ścieżki w bazie.
        migrations.AlterField(
            model_name='actor',
            name='photo',
            field=models.ImageField(blank=True, max_length=255, upload_to='actors/', validators=[catalog.validators.validate_catalog_image], verbose_name='zdjęcie'),
        ),
        migrations.AlterField(
            model_name='director',
            name='photo',
            field=models.ImageField(blank=True, max_length=255, upload_to='directors/', validators=[catalog.validators.validate_catalog_image], verbose_name='zdjęcie'),
        ),
        migrations.AlterField(
            model_name='film',
            name='poster',
            field=models.ImageField(blank=True, max_length=255, upload_to='posters/', validators=[catalog.validators.validate_catalog_image], verbose_name='plakat'),
        ),
        # Zmiana related_name (z "filmy" na "films") na relacjach wiele do wielu.
        migrations.AlterField(
            model_name='film',
            name='actors',
            field=models.ManyToManyField(blank=True, related_name='films', to='catalog.actor', verbose_name='aktorzy'),
        ),
        migrations.AlterField(
            model_name='film',
            name='directors',
            field=models.ManyToManyField(blank=True, related_name='films', to='catalog.director', verbose_name='reżyserzy'),
        ),
        migrations.AlterField(
            model_name='film',
            name='genres',
            field=models.ManyToManyField(blank=True, related_name='films', to='catalog.genre', verbose_name='gatunki'),
        ),
    ]
