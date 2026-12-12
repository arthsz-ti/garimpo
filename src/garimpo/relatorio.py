"""Relatório HTML autocontido (um arquivo só, abre em qualquer navegador)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jinja2 import Environment, PackageLoader, select_autoescape

from .analise import Analise


def _horas(h: float) -> str:
    if h != h:  # NaN
        return "–"
    if h < 1:
        return f"{h * 60:.0f} min"
    if h < 48:
        return f"{h:.1f} h"
    return f"{h / 24:.1f} dias"


def _pct(x: float) -> str:
    return f"{x:.0%}"


def _num(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".")


def _ambiente() -> Environment:
    env = Environment(
        loader=PackageLoader("garimpo", "templates"),
        autoescape=select_autoescape(["html", "j2"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters.update(horas=_horas, pct=_pct, num=_num)
    return env


def renderizar(analise: Analise) -> str:
    template = _ambiente().get_template("relatorio.html.j2")
    maior_carga = max(analise.recursos["horas"].max(), 1e-9)
    return template.render(
        a=analise,
        r=analise.resumo,
        oportunidades=analise.oportunidades.head(8).to_dict("records"),
        gargalos=analise.gargalos.to_dict("records"),
        variantes=analise.variantes.head(6).to_dict("records"),
        recursos=analise.recursos.head(12).to_dict("records"),
        maior_carga=maior_carga,
        economia=analise.economia_total_horas_mes(),
        gerado_em=datetime.now().strftime("%d/%m/%Y %H:%M"),
    )


def salvar(analise: Analise, destino: str | Path) -> Path:
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(renderizar(analise), encoding="utf-8")
    return destino
