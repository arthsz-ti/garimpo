import pandas as pd
import pytest

from garimpo.automacao import Pesos, ranquear


def _atividades(**extras):
    base = {
        "atividade": ["Digitar cadastro", "Analisar caso complexo", "Enviar e-mail automático"],
        "execucoes": [900, 300, 900],
        "horas_trabalhadas": [150.0, 150.0, 5.0],
        "execucao_cv": [0.10, 0.90, 0.0],
        "taxa_repeticao": [0.10, 0.0, 0.0],
        "parcela_sistema": [0.0, 0.0, 1.0],
        "espera_antes_mediana_h": [2.0, 30.0, 0.0],
    }
    base.update(extras)
    return pd.DataFrame(base)


def test_tarefa_repetitiva_manual_vence():
    ranking = ranquear(_atividades(), dias_no_periodo=30)
    assert ranking.loc[0, "atividade"] == "Digitar cadastro"


def test_etapa_ja_automatizada_tem_nota_zero():
    ranking = ranquear(_atividades(), dias_no_periodo=30).set_index("atividade")
    assert ranking.loc["Enviar e-mail automático", "nota"] == 0
    assert ranking.loc["Enviar e-mail automático", "motivos"] == [
        "já é executada quase toda por sistema"
    ]


def test_variabilidade_alta_reduz_nota():
    ranking = ranquear(_atividades(), dias_no_periodo=30).set_index("atividade")
    assert ranking.loc["Digitar cadastro", "nota"] > ranking.loc["Analisar caso complexo", "nota"]
    assert any("análise humana" in m for m in ranking.loc["Analisar caso complexo", "motivos"])


def test_economia_mensal_proporcional_ao_periodo():
    trinta = ranquear(_atividades(), dias_no_periodo=30).set_index("atividade")
    noventa = ranquear(_atividades(), dias_no_periodo=90).set_index("atividade")
    assert trinta.loc["Digitar cadastro", "horas_mes"] == pytest.approx(150)
    assert noventa.loc["Digitar cadastro", "horas_mes"] == pytest.approx(50)
    assert trinta.loc["Digitar cadastro", "economia_horas_mes"] == pytest.approx(90)


def test_ignora_atividades_raras():
    df = _atividades(execucoes=[900, 2, 900])
    ranking = ranquear(df, dias_no_periodo=30)
    assert "Analisar caso complexo" not in set(ranking["atividade"])


def test_pesos_personalizados_mudam_o_ranking():
    so_esforco = Pesos(volume=0, esforco=1, padronizacao=0, retrabalho=0)
    df = _atividades(execucao_cv=[0.1, 0.1, 0.0])
    ranking = ranquear(df, dias_no_periodo=30, pesos=so_esforco).set_index("atividade")
    assert ranking.loc["Digitar cadastro", "nota"] == ranking.loc["Analisar caso complexo", "nota"]


def test_sem_hora_de_fim_nao_ganha_ponto_por_padronizacao():
    df = _atividades(horas_trabalhadas=[0.0, 0.0, 0.0], execucao_cv=[0.0, 0.0, 0.0])
    ranking = ranquear(df, dias_no_periodo=30).set_index("atividade")
    digitar = ranking.loc["Digitar cadastro"]
    assert digitar["n_padronizacao"] == 0.5
    assert digitar["economia_horas_mes"] == 0
    assert any("sem hora de fim" in m for m in digitar["motivos"])
    assert not any("estável" in m for m in digitar["motivos"])
