"""Junta tudo: recebe o log e devolve uma análise completa."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import automacao, descoberta, mapa, metricas


@dataclass
class Analise:
    nome: str
    resumo: metricas.Resumo
    atividades: pd.DataFrame
    transicoes: pd.DataFrame
    variantes: pd.DataFrame
    gargalos: pd.DataFrame
    recursos: pd.DataFrame
    oportunidades: pd.DataFrame
    mapa_mermaid: str

    @property
    def dias(self) -> float:
        delta = self.resumo.periodo_fim - self.resumo.periodo_inicio
        return max(delta.total_seconds() / 86400, 1.0)

    def economia_total_horas_mes(self, top: int = 3) -> float:
        return float(self.oportunidades.head(top)["economia_horas_mes"].sum())

    def para_dict(self) -> dict:
        r = self.resumo
        return {
            "nome": self.nome,
            "resumo": {
                "casos": r.casos,
                "eventos": r.eventos,
                "atividades": r.atividades,
                "recursos": r.recursos,
                "periodo": [r.periodo_inicio.isoformat(), r.periodo_fim.isoformat()],
                "duracao_mediana_h": round(r.duracao_mediana_h, 2),
                "duracao_p90_h": round(r.duracao_p90_h, 2),
                "casos_com_retrabalho": round(r.casos_com_retrabalho, 4),
            },
            "oportunidades": [
                {
                    "atividade": o.atividade,
                    "nota": o.nota,
                    "economia_horas_mes": round(o.economia_horas_mes, 1),
                    "motivos": o.motivos,
                }
                for o in automacao.para_lista(self.oportunidades)
            ],
            "gargalos": [
                {
                    "de": g.origem,
                    "para": g.destino,
                    "espera_total_h": round(g.espera_total_h, 1),
                    "espera_mediana_h": round(g.espera_mediana_h, 1),
                }
                for g in self.gargalos.itertuples()
            ],
            "variantes": [
                {
                    "caminho": list(v.caminho),
                    "casos": int(v.casos),
                    "participacao": round(float(v.participacao), 4),
                }
                for v in self.variantes.head(10).itertuples()
            ],
        }


def analisar(log: pd.DataFrame, nome: str = "Processo", cobertura_mapa: float = 0.95) -> Analise:
    res = metricas.resumo(log)
    atividades = metricas.por_atividade(log)
    trans = descoberta.transicoes(log)
    garg = metricas.gargalos(trans)
    dias = max((res.periodo_fim - res.periodo_inicio).total_seconds() / 86400, 1.0)
    ranking = automacao.ranquear(atividades, dias_no_periodo=dias)

    principais = descoberta.filtrar_principais(trans, cobertura=cobertura_mapa)
    desenho = mapa.mermaid(
        principais,
        execucoes=dict(zip(atividades["atividade"], atividades["execucoes"], strict=True)),
        destacar={(g.origem, g.destino) for g in garg.head(3).itertuples()},
    )

    return Analise(
        nome=nome,
        resumo=res,
        atividades=atividades,
        transicoes=trans,
        variantes=descoberta.variantes(log),
        gargalos=garg,
        recursos=metricas.carga_por_recurso(log),
        oportunidades=ranking,
        mapa_mermaid=desenho,
    )
