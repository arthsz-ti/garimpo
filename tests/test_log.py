import pandas as pd
import pytest

from garimpo.log import Colunas, LogInvalido, carregar, normalizar


def test_ordena_e_numera_eventos_por_caso():
    bruto = pd.DataFrame(
        {
            "caso": ["X", "X", "Y"],
            "atividade": ["fim", "início", "único"],
            "inicio": ["2026-01-01 10:00", "2026-01-01 08:00", "2026-01-02 08:00"],
        }
    )
    log = normalizar(bruto)
    assert list(log.loc[log["caso"] == "X", "atividade"]) == ["início", "fim"]
    assert list(log["ordem"]) == [0, 1, 0]


def test_sem_coluna_fim_usa_inicio_e_recurso_desconhecido():
    bruto = pd.DataFrame({"caso": [1], "atividade": ["A"], "inicio": ["2026-01-01 08:00"]})
    log = normalizar(bruto)
    assert (log["fim"] == log["inicio"]).all()
    assert log.loc[0, "recurso"] == "desconhecido"
    assert log.loc[0, "caso"] == "1"


def test_remapeia_nomes_de_colunas():
    bruto = pd.DataFrame(
        {
            "ticket": ["T1"],
            "etapa": ["Abrir"],
            "quando": ["2026-03-01 09:00"],
            "quem": ["joão"],
        }
    )
    log = normalizar(
        bruto, Colunas(caso="ticket", atividade="etapa", inicio="quando", fim=None, recurso="quem")
    )
    assert log.loc[0, "recurso"] == "joão"


def test_descarta_datas_invalidas_e_corrige_fim_antes_do_inicio():
    bruto = pd.DataFrame(
        {
            "caso": ["A", "A"],
            "atividade": ["x", "y"],
            "inicio": ["2026-01-01 10:00", "não é data"],
            "fim": ["2026-01-01 09:00", "2026-01-01 11:00"],
        }
    )
    log = normalizar(bruto)
    assert len(log) == 1
    assert log.attrs["linhas_descartadas"] == 1
    assert log.loc[0, "fim"] == log.loc[0, "inicio"]


def test_erro_claro_quando_faltam_colunas():
    with pytest.raises(LogInvalido, match="atividade"):
        normalizar(pd.DataFrame({"caso": [1], "inicio": ["2026-01-01"]}))


def test_carrega_csv_com_ponto_e_virgula(tmp_path):
    arquivo = tmp_path / "log.csv"
    arquivo.write_text("caso;atividade;inicio\n1;A;2026-01-01 08:00\n1;B;2026-01-01 09:00\n")
    log = carregar(arquivo)
    assert list(log["atividade"]) == ["A", "B"]
