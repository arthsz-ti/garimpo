# ⛏ Garimpo

**Mineração de processos para descobrir o que vale a pena automatizar.**

[![CI](https://github.com/arthsz-ti/garimpo/actions/workflows/ci.yml/badge.svg)](https://github.com/arthsz-ti/garimpo/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

Antes de construir qualquer automação, alguém precisa responder: *qual etapa do processo
dá mais retorno se for automatizada?* Normalmente isso sai de entrevistas e de achismo.

O Garimpo responde com dados. Ele lê o **log de eventos** que quase todo sistema já guarda
(quem fez o quê, em qual caso, e quando), reconstrói o **processo como ele acontece de
verdade**, mede filas e retrabalho e gera um **ranking de oportunidades de automação**
com a estimativa de horas liberadas por mês.

<p align="center">
  <img src="docs/relatorio-topo.png" alt="Relatório gerado pelo Garimpo" width="900">
</p>

> Exemplo completo: baixe [`docs/relatorio-exemplo.html`](docs/relatorio-exemplo.html) e abra no navegador.

---

## O que ele entrega

| | |
|---|---|
| **Mapa do processo real** | Grafo de sequência direta: cada seta mostra quantos casos passaram por ali e quanto tempo ficaram parados. Os 3 maiores gargalos aparecem em vermelho. |
| **Ranking de automação** | Nota de 0 a 100 por etapa, com o *porquê* em linguagem de negócio e a economia estimada em horas/mês. |
| **Gargalos** | Transições onde os casos mais esperam (soma e mediana). |
| **Variantes** | Os caminhos completos mais comuns e quanto cada um demora. Mostra quanto o processo foge do "caminho feliz". |
| **Carga por recurso** | Horas por pessoa ou sistema, separando trabalho humano de automático. |
| **JSON** | Tudo exportável para alimentar outro painel ou pipeline. |

## Como a nota é calculada

Uma etapa é boa candidata quando **acontece muito**, **toma tempo de gente**, é
**executada sempre do mesmo jeito** e **gera retrabalho**. Cada critério vira uma nota de 0 a 1:

| Critério | Como é medido | Peso |
|---|---|---|
| Volume | execuções da etapa ÷ etapa mais frequente | 30% |
| Esforço | horas de execução ÷ etapa que mais consome horas | 30% |
| Padronização | `1 − coeficiente de variação` do tempo de execução (0,5 se o log não tiver hora de fim) | 25% |
| Retrabalho | fração de execuções repetidas no mesmo caso | 15% |

A média ponderada é multiplicada por dois fatores:

- **parcela manual**: etapas já feitas por sistema (`sistema`, `bot`, `api`… como palavra inteira no nome do recurso) zeram a nota;
- **julgamento** (`0,5 + 0,5 × padronização`): tempo muito variável costuma indicar
  análise humana, então a etapa perde pontos mesmo que consuma muitas horas.

A economia estimada assume que **60%** do tempo de uma etapa manual pode ser eliminado
(sobram exceções e conferências). Os pesos são configuráveis em `garimpo.automacao.Pesos`.

## Começando

```bash
git clone https://github.com/arthsz-ti/garimpo.git
cd garimpo
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .

# gera um log fictício (devolução de produtos de uma loja online)
garimpo exemplo -o exemplos/devolucoes.csv

# analisa e gera o relatório
garimpo analisar exemplos/devolucoes.csv -o saida/relatorio.html --json saida/resultado.json
```

Saída no terminal:

```
1500 casos · 15914 eventos · 16 atividades
duração mediana: 224.9 h · retrabalho em 29%

Top 3 para automatizar:
  1. Conferir dados do pedido                 nota  69.6   ~38 h/mês
  2. Lançar reembolso                         nota  56.8   ~27 h/mês
  3. Gerar etiqueta de postagem               nota  53.7   ~37 h/mês
```

### Usando o seu próprio log

Qualquer CSV ou XLSX com uma linha por evento serve. Colunas com outros nomes podem ser mapeadas:

```bash
garimpo analisar chamados.csv \
  --caso ticket_id --atividade status --inicio criado_em --fim "" --recurso responsavel
```

| Coluna | Obrigatória | Exemplo |
|---|---|---|
| `caso` | sim | `DEV-00042` |
| `atividade` | sim | `Conferir dados do pedido` |
| `inicio` | sim | `2026-06-03 10:15:00` |
| `fim` | não | `2026-06-03 10:24:00` (sem ela, o ranking usa só volume e retrabalho, e as horas não são estimadas) |
| `recurso` | não | `atendente_03`, `email_sistema` |

### Como biblioteca

```python
from garimpo import carregar, analisar

log = carregar("exemplos/devolucoes.csv")
resultado = analisar(log, nome="Devolução de produtos")

resultado.oportunidades[["atividade", "nota", "economia_horas_mes"]].head()
resultado.gargalos
print(resultado.mapa_mermaid)  # cole em qualquer lugar que renderize Mermaid
```

## Mapa do processo de exemplo

<details>
<summary>Ver o mapa gerado</summary>
<p align="center"><img src="docs/mapa.png" alt="Mapa do processo" width="560"></p>
</details>

## Estrutura

```
src/garimpo/
├── log.py          leitura, validação e normalização do log de eventos
├── descoberta.py   grafo de sequência direta, variantes, filtro de mapa
├── metricas.py     duração dos casos, tempos por atividade, carga, gargalos
├── automacao.py    nota de automação e economia estimada
├── mapa.py         desenho do processo em Mermaid
├── relatorio.py    relatório HTML (Jinja2)
├── sintetico.py    gerador de log fictício para demonstração
└── cli.py          linha de comando
tests/              31 testes (pytest), incluindo casos com resposta conhecida
```

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest
ruff check . && ruff format --check .
```

O CI roda lint, testes em Python 3.10, 3.12 e 3.13 e publica um relatório de exemplo como artefato.

## O que ainda está fraco

- **Os pesos da nota foram escolhidos à mão.** 30/30/25/15 é um ponto de partida razoável, não um
  resultado calibrado com automações que já foram feitas.
- **Só foi testado com dados fictícios.** O log de exemplo foi gerado com os problemas que a
  ferramenta procura, então acertar nele não prova que ela acerta em um processo real.
- **A economia de 60% é uma suposição**, igual para todas as etapas. Serve para comparar uma etapa
  com a outra, não para prometer horas a ninguém.
- **O tempo é corrido, não útil.** Noite e fim de semana entram na conta da fila, o que aumenta
  os gargalos de quem trabalha em horário comercial.

## Próximos passos

- [ ] Testar com um log público real e comparar o ranking com pesos diferentes
- [ ] Contar só horas úteis nas filas
- [ ] Leitura direta do formato XES (padrão de mineração de processos)
- [ ] Verificação de conformidade contra um fluxo esperado
- [ ] Filtro por período e comparação "antes × depois" de uma automação

## Sobre os dados

O processo de exemplo é **fictício** ("Loja Aurora", devolução de produtos), gerado por
`garimpo.sintetico` com semente fixa. Nenhum dado real de empresa ou cliente é usado.

---

Feito por [Arthur Saraiva](https://github.com/arthsz-ti) · Licença MIT
