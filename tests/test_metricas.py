import pytest

from garimpo import metricas
from garimpo.descoberta import transicoes


def test_resumo(log_simples):
    r = metricas.resumo(log_simples)
    assert (r.casos, r.eventos, r.atividades) == (3, 10, 3)
    assert r.casos_com_retrabalho == pytest.approx(1 / 3)


def test_por_atividade(log_simples):
    tab = metricas.por_atividade(log_simples).set_index("atividade")
    assert tab.loc["B", "execucoes"] == 4
    assert tab.loc["B", "casos"] == 3
    assert tab.loc["B", "taxa_repeticao"] == pytest.approx(0.25)
    assert tab.loc["B", "execucao_cv"] == pytest.approx(0.0)
    assert tab.loc["C", "parcela_sistema"] == pytest.approx(1.0)
    assert tab.loc["A", "horas_trabalhadas"] == pytest.approx(0.5)


@pytest.mark.parametrize(
    "recurso,esperado",
    [
        ("sistema", True),
        ("email_sistema", True),
        ("Bot-01", True),
        ("UiPath Bot", True),
        ("ana", False),
        ("Ana Botelho", False),
        ("Jobson", False),
    ],
)
def test_identifica_recursos_de_sistema(recurso, esperado):
    assert metricas.eh_sistema(recurso) is esperado


def test_gargalo_principal(log_simples):
    garg = metricas.gargalos(transicoes(log_simples), top=1)
    # B → B (3h40) e B → C (somadas 1h40+1h40+0h40) disputam; B → B tem mais espera total
    assert (garg.loc[0, "origem"], garg.loc[0, "destino"]) == ("B", "B")
