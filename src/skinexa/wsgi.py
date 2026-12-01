"""Ponto de entrada WSGI para execução em produção."""

from skinexa import create_app
from skinexa.core.config import ProductionConfig

app = create_app(ProductionConfig)
