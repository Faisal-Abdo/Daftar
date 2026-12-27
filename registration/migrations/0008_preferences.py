from decimal import Decimal

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def keep_current_rules(apps, schema_editor):
    """Until now every account had payday on the 25th and a 190 OMR target; existing accounts keep them."""
    Preferences = apps.get_model('registration', 'Preferences')
    User = apps.get_model('auth', 'User')
    Preferences.objects.bulk_create(
        Preferences(user_id=pk, salary_day=25, monthly_target=190) for pk in User.objects.values_list('pk', flat=True))


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('registration', '0007_savingsgoal_completed_on'),
    ]

    operations = [
        migrations.CreateModel(
            name='Preferences',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('salary_day', models.PositiveSmallIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(28)])),
                ('monthly_target', models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, validators=[django.core.validators.MinValueValidator(Decimal('0.01'))])),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='preferences', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.RunPython(keep_current_rules, migrations.RunPython.noop),
    ]
