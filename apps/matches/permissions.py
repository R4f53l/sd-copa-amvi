
from functools import cached_property

from django.shortcuts import get_object_or_404

from apps.accounts.decorators import (
    AdminRequiredMixin,  # noqa: F401 (reexportado para as views de partidas)
    MesarioOuAdminRequiredMixin,
    is_mesario_ou_admin,
)

from .models import Match


def can_manage_matches(user):
    # so administradores podem agendar partidas.
    return user.is_authenticated and user.is_admin


def can_officiate(user, match):
    # permite o acesso a administradores e aos mesários desta partida.
    if not is_mesario_ou_admin(user):
        return False
    if user.is_admin:
        return True
    return match.table_officials.filter(pk=user.pk).exists()


class MatchOfficialRequiredMixin(MesarioOuAdminRequiredMixin):
    # busca ``self.match`` pela URL e verifica se o usuário pode operá-la.

    match_url_kwarg = "pk"

    @cached_property
    def match(self):
        return get_object_or_404(
            Match.objects.select_related(
                "championship",
                "home_team__team",
                "away_team__team",
                "stadium__city",
            ),
            pk=self.kwargs[self.match_url_kwarg],
        )

    def test_func(self):
        return can_officiate(self.request.user, self.match)
