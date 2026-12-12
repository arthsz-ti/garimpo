import pandas as pd
import pytest

from garimpo.log import normalizar


@pytest.fixture
def log_simples() -> pd.DataFrame:
    """Três casos pequenos com resposta conhecida.

    C1: A → B → C          (caminho feliz)
    C2: A → B → C          (caminho feliz)
    C3: A → B → B → C      (retrabalho em B)
    """
    linhas = [
        ("C1", "A", "2026-01-05 09:00", "2026-01-05 09:10", "ana"),
        ("C1", "B", "2026-01-05 10:00", "2026-01-05 10:20", "ana"),
        ("C1", "C", "2026-01-05 12:00", "2026-01-05 12:05", "sistema"),
        ("C2", "A", "2026-01-06 09:00", "2026-01-06 09:10", "bia"),
        ("C2", "B", "2026-01-06 11:00", "2026-01-06 11:20", "bia"),
        ("C2", "C", "2026-01-06 13:00", "2026-01-06 13:05", "sistema"),
        ("C3", "A", "2026-01-07 09:00", "2026-01-07 09:10", "ana"),
        ("C3", "B", "2026-01-07 10:00", "2026-01-07 10:20", "ana"),
        ("C3", "B", "2026-01-07 15:00", "2026-01-07 15:20", "ana"),
        ("C3", "C", "2026-01-07 16:00", "2026-01-07 16:05", "sistema"),
    ]
    bruto = pd.DataFrame(linhas, columns=["caso", "atividade", "inicio", "fim", "recurso"])
    return normalizar(bruto)
