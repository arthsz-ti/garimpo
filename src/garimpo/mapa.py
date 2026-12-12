"""Desenho do mapa de processo em Mermaid (renderiza no GitHub e no navegador)."""

from __future__ import annotations

import re

import pandas as pd

from .descoberta import FIM, INICIO


def _id(nome: str, ids: dict[str, str]) -> str:
    if nome not in ids:
        ids[nome] = f"n{len(ids)}"
    return ids[nome]


def _rotulo(texto: str) -> str:
    return re.sub(r'["<>]', "", texto)


def _horas(h: float) -> str:
    if h < 1:
        return f"{h * 60:.0f} min"
    if h < 48:
        return f"{h:.1f} h"
    return f"{h / 24:.1f} d"


def mermaid(
    transicoes: pd.DataFrame,
    execucoes: dict[str, int] | None = None,
    destacar: set[tuple[str, str]] | None = None,
    direcao: str = "TD",
) -> str:
    """Gera o código Mermaid do grafo de sequência direta.

    - espessura da seta proporcional à frequência;
    - rótulo com frequência e espera mediana;
    - transições em `destacar` (gargalos) ficam em vermelho.
    """
    execucoes = execucoes or {}
    destacar = destacar or set()
    ids: dict[str, str] = {}
    linhas = [f"flowchart {direcao}"]

    nos = pd.unique(pd.concat([transicoes["origem"], transicoes["destino"]]))
    for nome in nos:
        nid = _id(nome, ids)
        if nome in (INICIO, FIM):
            linhas.append(f'    {nid}(("{_rotulo(nome)}"))')
        else:
            n = execucoes.get(nome)
            sufixo = f"<br/><small>{n}×</small>" if n else ""
            linhas.append(f'    {nid}["{_rotulo(nome)}{sufixo}"]')

    maximo = max(int(transicoes["frequencia"].max()), 1) if not transicoes.empty else 1
    estilos = []
    for i, t in enumerate(transicoes.itertuples()):
        rotulo = f"{t.frequencia}"
        if t.origem not in (INICIO,) and t.destino not in (FIM,) and t.espera_mediana_h > 0:
            rotulo += f" · {_horas(t.espera_mediana_h)}"
        linhas.append(f'    {ids[t.origem]} -->|"{rotulo}"| {ids[t.destino]}')
        largura = 1 + 4 * (t.frequencia / maximo)
        cor = "#d6453d" if (t.origem, t.destino) in destacar else "#5b6b7f"
        estilos.append(f"    linkStyle {i} stroke:{cor},stroke-width:{largura:.1f}px")

    linhas.extend(estilos)
    marcos = [ids[n] for n in (INICIO, FIM) if n in ids]
    linhas.append("    classDef marco fill:#1f2937,color:#fff,stroke:#1f2937")
    linhas.append("    classDef etapa fill:#eef3f8,stroke:#9fb3c8,color:#102a43")
    etapas = [v for k, v in ids.items() if k not in (INICIO, FIM)]
    if etapas:
        linhas.append(f"    class {','.join(etapas)} etapa")
    if marcos:
        linhas.append(f"    class {','.join(marcos)} marco")
    return "\n".join(linhas)
