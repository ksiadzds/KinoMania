from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('reservations', '0005_status_values'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='reservation',
            constraint=models.CheckConstraint(condition=models.Q(('seats_count__gte', 1)), name='reservations_reservation_seats_count_gte_1'),
        ),
        migrations.AddConstraint(
            model_name='reservation',
            constraint=models.CheckConstraint(condition=models.Q(('status__in', ['confirmed', 'cancelled'])), name='reservations_reservation_status_allowed'),
        ),
    ]
