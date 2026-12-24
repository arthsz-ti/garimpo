"""Linha de comando do Garimpo."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, relatorio, sintetico
from .analise import analisar
from .log import Colunas, LogInvalido, carregar


def _cmd_analisar(args: argparse.Namespace) -> int:
    colunas = Colunas(
        caso=args.caso,
        atividade=args.atividade,
        inicio=args.inicio,
        fim=args.fim or None,
        recurso=args.recurso or None,
    )
    try:
        log = carregar(args.arquivo, colunas, sep=args.sep)
    except (LogInvalido, FileNotFoundError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        return 2

    nome = args.nome or Path(args.arquivo).stem.replace("_", " ").replace("-", " ").title()
    resultado = analisar(log, nome=nome, cobertura_mapa=args.cobertura)

    destino = relatorio.salvar(resultado, args.saida)
    if args.json:
        Path(args.json).write_text(
            json.dumps(resultado.para_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
        )

    r = resultado.resumo
    print(f"{r.casos} casos · {r.eventos} eventos · {r.atividades} atividades")
    print(
        f"duração mediana: {r.duracao_mediana_h:.1f} h · retrabalho em {r.casos_com_retrabalho:.0%}"
    )
    print("\nTop 3 para automatizar:")
    for i, o in enumerate(resultado.oportunidades.head(3).itertuples(), start=1):
        print(f"  {i}. {o.atividade:<40} nota {o.nota:>5.1f}   ~{o.economia_horas_mes:.0f} h/mês")
    if not resultado.atividades["horas_trabalhadas"].any():
        print("\naviso: o log não tem hora de fim, então as horas não puderam ser estimadas.")
    print(f"\nrelatório: {destino}")
    return 0


def _cmd_exemplo(args: argparse.Namespace) -> int:
    df = sintetico.gerar(casos=args.casos, semente=args.semente)
    Path(args.saida).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.saida, index=False)
    print(f"{len(df)} eventos de {args.casos} casos fictícios em {args.saida}")
    return 0


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="garimpo",
        description="Descobre o processo real a partir de um log de eventos e aponta "
        "o que vale a pena automatizar.",
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="comando", required=True)

    a = sub.add_parser("analisar", help="analisa um log de eventos (CSV ou XLSX)")
    a.add_argument("arquivo")
    a.add_argument("-o", "--saida", default="saida/relatorio.html", help="arquivo HTML de saída")
    a.add_argument("--json", help="também exporta o resultado em JSON")
    a.add_argument("--nome", help="nome do processo no relatório")
    a.add_argument("--sep", help="separador do CSV (detectado automaticamente)")
    a.add_argument(
        "--cobertura",
        type=float,
        default=0.95,
        help="fração do fluxo exibida no mapa (0–1, padrão 0.95)",
    )
    a.add_argument("--caso", default="caso", help="nome da coluna do caso")
    a.add_argument("--atividade", default="atividade", help="nome da coluna da atividade")
    a.add_argument("--inicio", default="inicio", help="nome da coluna de início")
    a.add_argument("--fim", default="fim", help="nome da coluna de fim ('' se não houver)")
    a.add_argument("--recurso", default="recurso", help="nome da coluna de recurso")
    a.set_defaults(func=_cmd_analisar)

    e = sub.add_parser("exemplo", help="gera um log fictício para testar")
    e.add_argument("-o", "--saida", default="exemplos/devolucoes.csv")
    e.add_argument("--casos", type=int, default=1500)
    e.add_argument("--semente", type=int, default=42)
    e.set_defaults(func=_cmd_exemplo)
    return p


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
