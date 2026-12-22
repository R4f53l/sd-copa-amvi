"""
Superusuários criados antes de ``User.save()`` impor essa regra mantiveram
o perfil padrão de mesário. Atualiza essas contas para administradores.
"""

from django.db import migrations


def superusers_to_admin(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    User.objects.filter(is_superuser=True).update(role="ADMIN", is_staff=True)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        # Nada a reverter: o perfil anterior era apenas o valor padrão.
        migrations.RunPython(superusers_to_admin, migrations.RunPython.noop),
    ]
