"""Garimpo: mineração de processos para encontrar o que vale automatizar."""

from .analise import Analise, analisar
from .log import Colunas, LogInvalido, carregar, normalizar

__all__ = ["Analise", "Colunas", "LogInvalido", "analisar", "carregar", "normalizar"]
__version__ = "1.0.0"
