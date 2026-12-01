import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('repertoire', '0008_english_names'),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name='screening',
            name='repertoire_screening_price_grosze_gte_0',
        ),
        migrations.RenameField(model_name='screening', old_name='price_grosze', new_name='price'),
        # Kolumna zmienia typ z liczby całkowitej na numeric(8, 2). Wartości (grosze)
        # przelicza na złote następna migracja.
        migrations.AlterField(
            model_name='screening',
            name='price',
            field=models.DecimalField(decimal_places=2, max_digits=8, validators=[django.core.validators.MinValueValidator(0)], verbose_name='cena (zł)'),
        ),
        migrations.AddConstraint(
            model_name='screening',
            constraint=models.CheckConstraint(condition=models.Q(('price__gte', 0)), name='repertoire_screening_price_gte_0'),
        ),
    ]
