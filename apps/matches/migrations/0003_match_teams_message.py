# Gerada pelo Django 6.1.1 em 2026-10-19 21:46.

from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('championships', '0001_initial'),
        ('matches', '0002_seed_event_types_and_roles'),
        ('teams', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterConstraint(
            model_name='match',
            name='match_teams_must_differ',
            constraint=models.CheckConstraint(condition=models.Q(('home_team', models.F('away_team')), _negated=True), name='match_teams_must_differ', violation_error_message='The home and away teams must be different.'),
        ),
    ]
