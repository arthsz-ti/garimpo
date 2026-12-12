"""Gerador de log de eventos fictício para demonstração e testes.

Processo simulado: devolução de produtos em uma loja online fictícia
("Loja Aurora"). Tem exatamente os vícios que aparecem em processos reais:
caminho feliz, desvios, retrabalho, filas e etapas manuais repetitivas.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta

import pandas as pd

ATENDENTES = [f"atendente_{i:02d}" for i in range(1, 7)]
ANALISTAS = ["analista_ana", "analista_bruno", "analista_carla"]
ESTOQUE = ["estoque_diego", "estoque_elis"]
FINANCEIRO = ["financeiro_fabio", "financeiro_gabi"]


def _expediente(momento: datetime) -> datetime:
    """Empurra o horário para dentro do expediente (seg–sex, 8h–18h)."""
    while True:
        if momento.weekday() >= 5:
            momento = (momento + timedelta(days=7 - momento.weekday())).replace(hour=8, minute=0)
            continue
        if momento.hour < 8:
            momento = momento.replace(hour=8, minute=0)
        elif momento.hour >= 18:
            momento = (momento + timedelta(days=1)).replace(hour=8, minute=0)
            continue
        return momento


def gerar(casos: int = 1500, inicio: str = "2026-06-01", semente: int = 42) -> pd.DataFrame:
    rnd = random.Random(semente)
    t0 = datetime.fromisoformat(inicio)
    eventos: list[dict] = []

    def passo(
        caso: str,
        atividade: str,
        quando: datetime,
        minutos: float,
        recurso: str,
        manual: bool = True,
    ) -> datetime:
        comeco = _expediente(quando) if manual else quando
        termino = comeco + timedelta(minutes=max(minutos, 0.2))
        eventos.append(
            {
                "caso": caso,
                "atividade": atividade,
                "inicio": comeco,
                "fim": termino,
                "recurso": recurso,
            }
        )
        return termino

    def fila(horas_media: float) -> timedelta:
        return timedelta(hours=rnd.expovariate(1 / horas_media))

    for n in range(1, casos + 1):
        caso = f"DEV-{n:05d}"
        chegada = t0 + timedelta(minutes=rnd.uniform(0, 60 * 24 * 90))
        atendente = rnd.choice(ATENDENTES)

        t = passo(
            caso,
            "Registrar solicitação",
            chegada,
            rnd.uniform(1, 3),
            "portal_sistema",
            manual=False,
        )
        # Conferência manual de dados copiados entre telas: rápida, repetitiva e estável.
        t = passo(caso, "Conferir dados do pedido", t + fila(3), rnd.gauss(9, 1.2), atendente)

        if rnd.random() < 0.18:  # dados divergentes → retrabalho
            t = passo(
                caso, "Solicitar correção ao cliente", t + fila(1), rnd.gauss(6, 1), atendente
            )
            t = passo(caso, "Conferir dados do pedido", t + fila(30), rnd.gauss(9, 1.2), atendente)

        if rnd.random() < 0.35:
            t = passo(caso, "Solicitar fotos do produto", t + fila(1), rnd.gauss(5, 1), atendente)
            t = passo(caso, "Receber fotos", t + fila(20), 1, "portal_sistema", manual=False)

        analista = rnd.choice(ANALISTAS)
        t = passo(
            caso,
            "Analisar motivo da devolução",
            t + fila(18),
            rnd.lognormvariate(2.8, 0.7),
            analista,
        )

        if rnd.random() < 0.12:
            passo(caso, "Reprovar devolução", t + fila(2), rnd.gauss(7, 1.5), analista)
            continue

        t = passo(caso, "Aprovar devolução", t + fila(1), rnd.gauss(3, 0.5), analista)
        # Gerar etiqueta digitando endereço no site da transportadora: candidata clássica.
        t = passo(caso, "Gerar etiqueta de postagem", t + fila(6), rnd.gauss(12, 1.5), atendente)
        t = passo(caso, "Enviar etiqueta ao cliente", t + fila(1), rnd.gauss(4, 0.6), atendente)

        t = passo(
            caso,
            "Receber produto no centro de distribuição",
            t + fila(96),
            2,
            "transportadora_api",
            manual=False,
        )
        t = passo(
            caso,
            "Inspecionar produto",
            t + fila(30),
            rnd.lognormvariate(2.5, 0.6),
            rnd.choice(ESTOQUE),
        )

        if rnd.random() < 0.07:
            t = passo(caso, "Abrir disputa com cliente", t + fila(4), rnd.gauss(25, 6), analista)
            t = passo(
                caso,
                "Analisar motivo da devolução",
                t + fila(24),
                rnd.lognormvariate(2.8, 0.7),
                analista,
            )

        # Lançar reembolso manualmente no sistema de pagamentos: repetitivo e com erros.
        fin = rnd.choice(FINANCEIRO)
        t = passo(caso, "Lançar reembolso", t + fila(26), rnd.gauss(8, 1), fin)
        if rnd.random() < 0.09:
            t = passo(caso, "Estornar lançamento incorreto", t + fila(5), rnd.gauss(10, 2), fin)
            t = passo(caso, "Lançar reembolso", t + fila(3), rnd.gauss(8, 1), fin)
        passo(caso, "Notificar cliente", t + fila(0.2), 0.5, "email_sistema", manual=False)

    df = pd.DataFrame(eventos)
    df["inicio"] = df["inicio"].dt.round("s")
    df["fim"] = df["fim"].dt.round("s")
    return df.sort_values(["caso", "inicio"]).reset_index(drop=True)
