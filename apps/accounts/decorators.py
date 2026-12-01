"""Regras de acesso compartilhadas pelas páginas renderizadas no servidor."""

from functools import wraps

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import resolve_url


def is_admin(user):
    # informa se o usuário tem privilégios de administrador.
    return user.is_authenticated and (
        user.is_superuser
        or user.is_staff
        or getattr(user, "role", None) == "ADMIN"
    )


def is_mesario_ou_admin(user):
    # informa se o usuário pode acessar o painel de operação das partidas.
    return user.is_authenticated and (
        is_admin(user) or getattr(user, "role", None) == "TABLE_OFFICIAL"
    )


def admin_required(view_func):
    # exige login e privilégios de administrador em uma view baseada em função.
    return _role_required(is_admin)(view_func)


def mesario_ou_admin_required(view_func):
    # exige login e perfil de administrador ou mesário.
    return _role_required(is_mesario_ou_admin)(view_func)


def _role_required(test_func):
    # redireciona visitantes e responde 403 quando um usuário não tem acesso.

    def decorator(view_func):
        @wraps(view_func)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                login_url = resolve_url("accounts:login")
                return redirect_to_login(request.get_full_path(), login_url)
            if not test_func(request.user):
                raise PermissionDenied
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    # versão para views baseadas em classe de :func:`admin_required`

    def test_func(self):
        return is_admin(self.request.user)


class MesarioOuAdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Versão para views baseadas em classe de :func:`mesario_ou_admin_required`."""

    def test_func(self):
        return is_mesario_ou_admin(self.request.user)
