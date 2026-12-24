"""Indicadores de desempenho por caso e por atividade."""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

RECURSOS_DE_SISTEMA = frozenset(
    {
        "sistema",
        "system",
        "bot",
        "chatbot",
        "robo",
        "robô",
        "api",
        "job",
        "integracao",
        "integração",
    }
)


@dataclass(frozen=True)
class Resumo:
    casos: int
    eventos: int
    atividades: int
    recursos: int
    periodo_inicio: pd.Timestamp
    periodo_fim: pd.Timestamp
    duracao_mediana_h: float
    duracao_p90_h: float
    casos_com_retrabalho: float


def eh_sistema(recurso: str) -> bool:
    """Compara palavras inteiras: "bot-01" é sistema, "Ana Botelho" é pessoa."""
    palavras = re.split(r"[\W\d_]+", str(recurso).lower())
    return not RECURSOS_DE_SISTEMA.isdisjoint(palavras)


def duracao_casos(log: pd.DataFrame) -> pd.DataFrame:
    grupos = log.groupby("caso")
    tabela = pd.DataFrame(
        {
            "inicio": grupos["inicio"].min(),
            "fim": grupos["fim"].max(),
            "passos": grupos.size(),
            "atividades_distintas": grupos["atividade"].nunique(),
        }
    )
    tabela["duracao_h"] = (tabela["fim"] - tabela["inicio"]).dt.total_seconds() / 3600
    tabela["retrabalho"] = tabela["passos"] > tabela["atividades_distintas"]
    return tabela.reset_index()


def resumo(log: pd.DataFrame) -> Resumo:
    casos = duracao_casos(log)
    return Resumo(
        casos=int(casos.shape[0]),
        eventos=int(log.shape[0]),
        atividades=int(log["atividade"].nunique()),
        recursos=int(log["recurso"].nunique()),
        periodo_inicio=log["inicio"].min(),
        periodo_fim=log["fim"].max(),
        duracao_mediana_h=float(casos["duracao_h"].median()),
        duracao_p90_h=float(casos["duracao_h"].quantile(0.9)),
        casos_com_retrabalho=float(casos["retrabalho"].mean()),
    )


def por_atividade(log: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por atividade com volume, tempos, espera e retrabalho."""
    df = log.copy()
    df["execucao_min"] = (df["fim"] - df["inicio"]).dt.total_seconds() / 60
    fim_anterior = df.groupby("caso")["fim"].shift(1)
    df["espera_antes_h"] = ((df["inicio"] - fim_anterior).dt.total_seconds() / 3600).clip(lower=0)
    df["repeticao"] = df.groupby(["caso", "atividade"]).cumcount() > 0
    df["por_sistema"] = df["recurso"].map(eh_sistema)

    total_casos = df["caso"].nunique()
    grupos = df.groupby("atividade")
    tabela = pd.DataFrame(
        {
            "execucoes": grupos.size(),
            "casos": grupos["caso"].nunique(),
            "execucao_media_min": grupos["execucao_min"].mean(),
            "execucao_mediana_min": grupos["execucao_min"].median(),
            "execucao_cv": grupos["execucao_min"].std(ddof=0) / grupos["execucao_min"].mean(),
            "horas_trabalhadas": grupos["execucao_min"].sum() / 60,
            "espera_antes_mediana_h": grupos["espera_antes_h"].median(),
            "espera_antes_total_h": grupos["espera_antes_h"].sum(),
            "taxa_repeticao": grupos["repeticao"].mean(),
            "recursos": grupos["recurso"].nunique(),
            "parcela_sistema": grupos["por_sistema"].mean(),
        }
    )
    tabela["execucao_cv"] = tabela["execucao_cv"].fillna(0.0)
    tabela["espera_antes_mediana_h"] = tabela["espera_antes_mediana_h"].fillna(0.0)
    tabela["cobertura_casos"] = tabela["casos"] / total_casos
    return tabela.sort_values("execucoes", ascending=False).reset_index()


def carga_por_recurso(log: pd.DataFrame) -> pd.DataFrame:
    df = log.copy()
    df["execucao_h"] = (df["fim"] - df["inicio"]).dt.total_seconds() / 3600
    tabela = (
        df.groupby("recurso")
        .agg(
            execucoes=("caso", "size"),
            casos=("caso", "nunique"),
            horas=("execucao_h", "sum"),
            atividades=("atividade", "nunique"),
        )
        .sort_values("horas", ascending=False)
        .reset_index()
    )
    tabela["tipo"] = tabela["recurso"].map(lambda r: "sistema" if eh_sistema(r) else "pessoa")
    return tabela


def gargalos(transicoes: pd.DataFrame, top: int = 5) -> pd.DataFrame:
    """Transições onde o caso mais fica parado (soma total de espera)."""
    reais = transicoes[transicoes["espera_total_h"] > 0]
    return reais.sort_values("espera_total_h", ascending=False).head(top).reset_index(drop=True)
