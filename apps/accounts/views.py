"""Gerenciamento de contas e painel do mesário, renderizados pelo servidor."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth import views as auth_views
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.translation import gettext as _

from apps.accounts.decorators import admin_required, mesario_ou_admin_required
from apps.matches.models import Match

from .forms import TableOfficialCreationForm

User = get_user_model()


@admin_required
def official_create(request):
    # permite que administradores criem contas sempre com perfil de mesário
    if request.method == "POST":
        form = TableOfficialCreationForm(request.POST)
        if form.is_valid():
            official = form.save()
            messages.success(
                request,
                _("Table official %(username)s created.")
                % {"username": official.username},
            )
            return redirect("accounts:official_dashboard")
    else:
        form = TableOfficialCreationForm()

    return render(
        request,
        "accounts/table_official_form.html",
        {"form": form},
    )


@mesario_ou_admin_required
def official_dashboard(request):
    # lista somente as partidas atribuídas à pessoa autenticada
    matches = (
        Match.objects.filter(table_officials=request.user)
        .select_related(
            "championship",
            "home_team__team",
            "away_team__team",
            "stadium__city",
        )
        .order_by("scheduled_at")
    )
    return render(
        request,
        "accounts/official_dashboard.html",
        {"matches": matches},
    )


class PasswordChangeView(auth_views.PasswordChangeView):
    # troca de senha do Django com autenticação por sessão e modelo do projeto

    template_name = "accounts/password_change_form.html"
    success_url = reverse_lazy("accounts:password_change_done")


class PasswordChangeDoneView(
    LoginRequiredMixin, auth_views.PasswordChangeDoneView
):
    # exige autenticação também para acessar a página de confirmação.

    template_name = "accounts/password_change_done.html"


class PasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # aviso de desenvolvimento, exibido enquanto os e-mails vão para o terminal.
        context["email_to_console"] = settings.EMAIL_BACKEND.endswith(
            "console.EmailBackend"
        )
        return context
