"""
Configuração WSGI do projeto config.

Disponibiliza a aplicação WSGI na variável de módulo chamada ``application``.

Para saber mais sobre este arquivo, consulte
https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
