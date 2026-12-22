"""
Blocos abstratos compartilhados pelos contextos delimitados.

Este pacote propositalmente *não* é um app Django (não está em
INSTALLED_APPS e não possui tabelas). Ele contém apenas modelos abstratos,
para que as regras de negócio não se acumulem aqui.
"""

import uuid

from django.db import models
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        abstract = True
