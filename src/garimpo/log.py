"""Leitura e validação de logs de eventos.

Um log de eventos é uma tabela em que cada linha é uma atividade executada
dentro de um caso (um pedido, um chamado, uma solicitação...). O Garimpo
espera, no mínimo, as colunas abaixo; os nomes podem ser remapeados.

    caso       identificador do caso
    atividade  nome da etapa executada
    inicio     data/hora em que a etapa começou
    fim        data/hora em que a etapa terminou   (opcional)
    recurso    quem executou: pessoa, time ou sistema (opcional)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

OBRIGATORIAS = ("caso", "atividade", "inicio")
OPCIONAIS = ("fim", "recurso")


class LogInvalido(ValueError):
    """O arquivo não tem o formato mínimo de um log de eventos."""


@dataclass(frozen=True)
class Colunas:
    caso: str = "caso"
    atividade: str = "atividade"
    inicio: str = "inicio"
    fim: str | None = "fim"
    recurso: str | None = "recurso"

    def mapa(self) -> dict[str, str]:
        pares = {
            self.caso: "caso",
            self.atividade: "atividade",
            self.inicio: "inicio",
        }
        if self.fim:
            pares[self.fim] = "fim"
        if self.recurso:
            pares[self.recurso] = "recurso"
        return pares


def carregar(
    caminho: str | Path, colunas: Colunas | None = None, sep: str | None = None
) -> pd.DataFrame:
    """Lê um CSV (ou XLSX) e devolve o log normalizado."""
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(caminho)
    if caminho.suffix.lower() in {".xlsx", ".xls"}:
        bruto = pd.read_excel(caminho)
    else:
        bruto = pd.read_csv(caminho, sep=sep, engine="python")
    return normalizar(bruto, colunas)


def normalizar(bruto: pd.DataFrame, colunas: Colunas | None = None) -> pd.DataFrame:
    """Renomeia, converte tipos, ordena e valida o log."""
    colunas = colunas or Colunas()
    mapa = {orig: dest for orig, dest in colunas.mapa().items() if orig in bruto.columns}
    df = bruto.rename(columns=mapa)

    faltando = [c for c in OBRIGATORIAS if c not in df.columns]
    if faltando:
        raise LogInvalido(
            f"Colunas obrigatórias ausentes: {', '.join(faltando)}. "
            f"Encontradas: {', '.join(map(str, bruto.columns))}"
        )

    manter = [c for c in (*OBRIGATORIAS, *OPCIONAIS) if c in df.columns]
    df = df[manter].copy()

    df["caso"] = df["caso"].astype(str)
    df["atividade"] = df["atividade"].astype(str).str.strip()
    df["inicio"] = pd.to_datetime(df["inicio"], errors="coerce")
    if "fim" in df.columns:
        df["fim"] = pd.to_datetime(df["fim"], errors="coerce")
    else:
        df["fim"] = df["inicio"]
    df["fim"] = df["fim"].fillna(df["inicio"])
    if "recurso" not in df.columns:
        df["recurso"] = "desconhecido"
    df["recurso"] = df["recurso"].fillna("desconhecido").astype(str)

    invalidas = df["inicio"].isna().sum()
    if invalidas == len(df):
        raise LogInvalido("Nenhuma data de início pôde ser interpretada.")
    df = df.dropna(subset=["inicio"])

    invertidas = df["fim"] < df["inicio"]
    df.loc[invertidas, "fim"] = df.loc[invertidas, "inicio"]

    df = df.sort_values(["caso", "inicio", "fim"], kind="stable").reset_index(drop=True)
    df["ordem"] = df.groupby("caso").cumcount()
    df.attrs["linhas_descartadas"] = int(invalidas)
    return df
