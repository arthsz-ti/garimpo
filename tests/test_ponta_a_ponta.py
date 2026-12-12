import json

from garimpo import analisar, sintetico
from garimpo.cli import main
from garimpo.log import normalizar


def test_exemplo_sintetico_e_reproduzivel():
    a = sintetico.gerar(casos=50, semente=7)
    b = sintetico.gerar(casos=50, semente=7)
    assert a.equals(b)
    assert a["caso"].nunique() == 50


def test_analise_encontra_as_etapas_manuais_repetitivas():
    log = normalizar(sintetico.gerar(casos=400, semente=1))
    top3 = set(analisar(log).oportunidades.head(3)["atividade"])
    assert "Conferir dados do pedido" in top3
    assert "Registrar solicitação" not in top3  # já é feita por sistema


def test_cli_gera_html_e_json(tmp_path):
    csv = tmp_path / "log.csv"
    html = tmp_path / "rel.html"
    js = tmp_path / "rel.json"
    assert main(["exemplo", "-o", str(csv), "--casos", "80"]) == 0
    assert main(["analisar", str(csv), "-o", str(html), "--json", str(js), "--nome", "Teste"]) == 0

    conteudo = html.read_text(encoding="utf-8")
    assert "Garimpo · Teste" in conteudo
    assert "flowchart TD" in conteudo
    dados = json.loads(js.read_text(encoding="utf-8"))
    assert dados["resumo"]["casos"] == 80
    assert dados["oportunidades"]


def test_cli_retorna_erro_para_arquivo_invalido(tmp_path, capsys):
    ruim = tmp_path / "ruim.csv"
    ruim.write_text("a,b\n1,2\n")
    assert main(["analisar", str(ruim)]) == 2
    assert "Colunas obrigatórias ausentes" in capsys.readouterr().err
