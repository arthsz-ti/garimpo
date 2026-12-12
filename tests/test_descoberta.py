from garimpo.descoberta import FIM, INICIO, filtrar_principais, transicoes, variantes


def _freq(tab, origem, destino):
    linha = tab[(tab["origem"] == origem) & (tab["destino"] == destino)]
    return int(linha["frequencia"].iloc[0]) if not linha.empty else 0


def test_conta_transicoes_diretas(log_simples):
    tab = transicoes(log_simples)
    assert _freq(tab, "A", "B") == 3
    assert _freq(tab, "B", "C") == 3
    assert _freq(tab, "B", "B") == 1
    assert _freq(tab, INICIO, "A") == 3
    assert _freq(tab, "C", FIM) == 3


def test_espera_mediana_entre_etapas(log_simples):
    tab = transicoes(log_simples, incluir_extremos=False)
    a_b = tab[(tab["origem"] == "A") & (tab["destino"] == "B")].iloc[0]
    # esperas: 50 min, 110 min, 50 min → mediana 50 min
    assert abs(a_b["espera_mediana_h"] - 50 / 60) < 1e-9


def test_variantes_ordenadas_por_frequencia(log_simples):
    tab = variantes(log_simples)
    assert tab.loc[0, "caminho"] == ("A", "B", "C")
    assert tab.loc[0, "casos"] == 2
    assert abs(tab["participacao"].sum() - 1) < 1e-9
    assert tab.loc[1, "passos"] == 4


def test_filtro_mantem_caminho_principal(log_simples):
    tab = transicoes(log_simples)
    filtrada = filtrar_principais(tab, cobertura=0.8)
    assert len(filtrada) < len(tab)
    assert _freq(filtrada, "A", "B") == 3
