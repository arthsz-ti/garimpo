"""Ranking de oportunidades de automação.

A ideia é a mesma de uma conversa de levantamento com o time de negócio,
só que com números: uma etapa é boa candidata quando acontece muito, toma
tempo de gente, é executada sempre do mesmo jeito e gera retrabalho.

Cada critério vira uma nota de 0 a 1; a nota final (0 a 100) é a média
ponderada, multiplicada pela parcela da etapa que ainda é manual e por um
fator de "julgamento": etapas com tempo muito variável costumam depender de
análise humana e perdem pontos, mesmo que consumam muitas horas.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass(frozen=True)
class Pesos:
    volume: float = 0.30
    esforco: float = 0.30
    padronizacao: float = 0.25
    retrabalho: float = 0.15

    def total(self) -> float:
        return self.volume + self.esforco + self.padronizacao + self.retrabalho


@dataclass
class Oportunidade:
    atividade: str
    nota: float
    horas_mes: float
    economia_horas_mes: float
    motivos: list[str] = field(default_factory=list)


#: fração do tempo de uma etapa que normalmente se consegue eliminar.
#: Conservador de propósito: sobram exceções e conferências humanas.
FRACAO_AUTOMATIZAVEL = 0.6

#: padronização usada quando o log não tem hora de fim. Sem duração não dá para
#: saber se a etapa é estável, então ela não ganha nem perde pontos por isso.
PADRONIZACAO_DESCONHECIDA = 0.5


def _normalizar(serie: pd.Series) -> pd.Series:
    maximo = serie.max()
    if not maximo or pd.isna(maximo):
        return serie * 0.0
    return serie / maximo


def ranquear(
    atividades: pd.DataFrame,
    dias_no_periodo: float,
    pesos: Pesos | None = None,
    minimo_execucoes: int = 5,
) -> pd.DataFrame:
    """Recebe a saída de `metricas.por_atividade` e devolve o ranking."""
    pesos = pesos or Pesos()
    df = atividades[atividades["execucoes"] >= minimo_execucoes].copy()
    if df.empty:
        return df.assign(nota=[], economia_horas_mes=[], motivos=[])

    df["n_volume"] = _normalizar(df["execucoes"])
    df["n_esforco"] = _normalizar(df["horas_trabalhadas"])
    df["sem_duracao"] = df["horas_trabalhadas"] <= 0
    df["n_padronizacao"] = (1 - df["execucao_cv"].clip(0, 1)).mask(
        df["sem_duracao"], PADRONIZACAO_DESCONHECIDA
    )
    df["n_retrabalho"] = (df["taxa_repeticao"] * 4).clip(0, 1)
    df["manual"] = 1 - df["parcela_sistema"]

    soma = (
        pesos.volume * df["n_volume"]
        + pesos.esforco * df["n_esforco"]
        + pesos.padronizacao * df["n_padronizacao"]
        + pesos.retrabalho * df["n_retrabalho"]
    ) / pesos.total()
    julgamento = 0.5 + 0.5 * df["n_padronizacao"]
    df["nota"] = (100 * soma * julgamento * df["manual"]).round(1)

    fator_mes = 30 / max(dias_no_periodo, 1)
    df["horas_mes"] = df["horas_trabalhadas"] * fator_mes
    df["economia_horas_mes"] = df["horas_mes"] * df["manual"] * FRACAO_AUTOMATIZAVEL
    df["motivos"] = df.apply(_motivos, axis=1)
    return df.sort_values("nota", ascending=False).reset_index(drop=True)


def _motivos(linha: pd.Series) -> list[str]:
    motivos = []
    if linha["manual"] < 0.2:
        return ["já é executada quase toda por sistema"]
    if linha["n_volume"] >= 0.6:
        motivos.append(f"alto volume ({int(linha['execucoes'])} execuções)")
    if linha["n_esforco"] >= 0.5:
        motivos.append(f"consome {linha['horas_mes']:.0f} h/mês de trabalho")
    if linha["sem_duracao"]:
        motivos.append("sem hora de fim no log: esforço e estabilidade não medidos")
    elif linha["n_padronizacao"] >= 0.7:
        motivos.append("tempo de execução muito estável (regra clara)")
    elif linha["n_padronizacao"] <= 0.35:
        motivos.append("tempo muito variável: provável análise humana")
    if linha["taxa_repeticao"] >= 0.08:
        motivos.append(f"{linha['taxa_repeticao']:.0%} das execuções são retrabalho")
    if linha["espera_antes_mediana_h"] >= 8:
        motivos.append(f"fila antes da etapa: mediana de {linha['espera_antes_mediana_h']:.0f} h")
    return motivos or ["sem destaque nos critérios"]


def para_lista(ranking: pd.DataFrame, top: int = 10) -> list[Oportunidade]:
    return [
        Oportunidade(
            atividade=linha.atividade,
            nota=float(linha.nota),
            horas_mes=float(linha.horas_mes),
            economia_horas_mes=float(linha.economia_horas_mes),
            motivos=list(linha.motivos),
        )
        for linha in ranking.head(top).itertuples()
    ]
