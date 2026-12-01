"""Pequenas funções de validação compartilhadas pelos contextos delimitados."""

import uuid


def is_uuid(value):
    """Retorna verdadeiro se ``value`` for um UUID válido, como uma chave primária."""
    try:
        uuid.UUID(str(value))
    except ValueError:
        return False
    return True
