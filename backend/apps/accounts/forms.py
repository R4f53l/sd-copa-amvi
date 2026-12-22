"""Formulários para criação e gerenciamento de contas."""

from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from apps.shared.forms import BootstrapFormMixin

User = get_user_model()


class TableOfficialCreationForm(BootstrapFormMixin, UserCreationForm):
    # cria uma conta de mesário sem permitir que o formulário eleve o perfil

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "email",
            "first_name",
            "last_name",
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.TABLE_OFFICIAL
        user.is_staff = False
        if commit:
            user.save()
            self.save_m2m()
        return user
