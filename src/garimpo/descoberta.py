"""Descoberta do processo real: transições, variantes, início e fim."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

INICIO = "▶ início"
FIM = "■ fim"


@dataclass(frozen=True)
class Transicao:
    origem: str
    destino: str
    frequencia: int
    espera_mediana_h: float


def transicoes(log: pd.DataFrame, incluir_extremos: bool = True) -> pd.DataFrame:
    """Grafo de sequência direta (directly-follows graph).

    Para cada par (A → B) conta quantas vezes B aconteceu logo depois de A no
    mesmo caso e mede a espera entre o fim de A e o início de B.
    """
    df = log[["caso", "atividade", "inicio", "fim"]].copy()
    df["proxima"] = df.groupby("caso")["atividade"].shift(-1)
    df["inicio_proxima"] = df.groupby("caso")["inicio"].shift(-1)
    pares = df.dropna(subset=["proxima"]).copy()
    pares["espera_h"] = (pares["inicio_proxima"] - pares["fim"]).dt.total_seconds().clip(
        lower=0
    ) / 3600

    tabela = (
        pares.groupby(["atividade", "proxima"])
        .agg(
            frequencia=("caso", "size"),
            espera_mediana_h=("espera_h", "median"),
            espera_total_h=("espera_h", "sum"),
        )
        .reset_index()
        .rename(columns={"atividade": "origem", "proxima": "destino"})
    )

    if incluir_extremos:
        primeiros = log.loc[log["ordem"] == 0, "atividade"].value_counts()
        ultimos = log.groupby("caso")["atividade"].last().value_counts()
        extras = [
            {
                "origem": INICIO,
                "destino": a,
                "frequencia": int(n),
                "espera_mediana_h": 0.0,
                "espera_total_h": 0.0,
            }
            for a, n in primeiros.items()
        ] + [
            {
                "origem": a,
                "destino": FIM,
                "frequencia": int(n),
                "espera_mediana_h": 0.0,
                "espera_total_h": 0.0,
            }
            for a, n in ultimos.items()
        ]
        tabela = pd.concat([tabela, pd.DataFrame(extras)], ignore_index=True)

    return tabela.sort_values("frequencia", ascending=False).reset_index(drop=True)


def variantes(log: pd.DataFrame) -> pd.DataFrame:
    """Agrupa casos pelo caminho percorrido (sequência de atividades)."""
    caminhos = log.groupby("caso")["atividade"].agg(tuple)
    duracao = log.groupby("caso")["fim"].max() - log.groupby("caso")["inicio"].min()
    base = pd.DataFrame({"caminho": caminhos, "duracao_h": duracao.dt.total_seconds() / 3600})
    tabela = (
        base.groupby("caminho")
        .agg(casos=("duracao_h", "size"), duracao_mediana_h=("duracao_h", "median"))
        .reset_index()
        .sort_values(["casos", "duracao_mediana_h"], ascending=[False, True])
        .reset_index(drop=True)
    )
    tabela["participacao"] = tabela["casos"] / tabela["casos"].sum()
    tabela["acumulado"] = tabela["participacao"].cumsum()
    tabela["passos"] = tabela["caminho"].map(len)
    return tabela


def filtrar_principais(tab: pd.DataFrame, cobertura: float = 0.9) -> pd.DataFrame:
    """Mantém as transições mais frequentes até cobrir `cobertura` do fluxo.

    Logs reais geram mapas "espaguete"; esse corte deixa o desenho legível
    sem esconder o caminho principal.
    """
    if tab.empty:
        return tab
    ordenada = tab.sort_values("frequencia", ascending=False)
    acumulado = ordenada["frequencia"].cumsum() / ordenada["frequencia"].sum()
    corte = int((acumulado < cobertura).sum()) + 1
    return ordenada.head(corte).reset_index(drop=True)
