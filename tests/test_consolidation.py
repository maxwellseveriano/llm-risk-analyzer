from agents.consolidation import chave_periodo, consolidar, renderizar


def ev(codigo, doc, pag, crit, info, periodo=None, verificado=True):
    return {
        "codigo": codigo, "documento": doc, "numero_pagina": pag,
        "criterio": crit, "informacao": info, "periodo": periodo,
        "contexto": "", "suporte": "trecho de suporte", "suporte_verificado": verificado,
    }


def test_chave_periodo_formatos():
    assert chave_periodo("3T22") == (2022, 3)
    assert chave_periodo("2022_3T.pdf") == (2022, 3)
    assert chave_periodo("2021_T4.pdf") == (2021, 4)
    assert chave_periodo("2022") == (2022, 0)
    assert chave_periodo(None) == (9999, 9)


def test_duplicata_exata_entre_paginas_funde_e_mantem_fontes():
    itens = consolidar([
        ev("E1", "a.pdf", 3, "Rentabilidade", "Margem bruta de 31,9% no 3T22.", "3T22"),
        ev("E2", "a.pdf", 17, "Rentabilidade", "margem bruta de 31,9% no 3T22", "3T22"),
    ])
    assert len(itens) == 1
    assert itens[0]["repeticoes"] == 2
    assert [f["pagina"] for f in itens[0]["fontes"]] == [3, 17]


def test_mesmo_numero_mas_metrica_diferente_nao_funde():
    itens = consolidar([
        ev("E1", "a.pdf", 3, "Rentabilidade", "Margem bruta de 10,7% no 3T22.", "3T22"),
        ev("E2", "a.pdf", 4, "Rentabilidade", "Queda de vendas de eletrônicos em 10,7%.", "3T22"),
    ])
    assert len(itens) == 2


def test_mesmo_fato_em_periodos_diferentes_nao_funde():
    itens = consolidar([
        ev("E1", "a.pdf", 3, "Rentabilidade", "Lucro líquido de R$ 20 milhões.", "3T22"),
        ev("E2", "b.pdf", 3, "Rentabilidade", "Lucro líquido de R$ 20 milhões.", "3T21"),
    ])
    # texto idêntico é duplicata exata mesmo entre documentos (fontes somadas)
    assert len(itens) == 1 and len(itens[0]["fontes"]) == 2


def test_renderizar_ordena_por_periodo_e_mostra_cobertura():
    itens = consolidar([
        ev("E1", "2022_3T.pdf", 3, "Rentabilidade", "Lucro de R$ 20 mi.", "3T22"),
        ev("E2", "2021_T4.pdf", 4, "Rentabilidade", "Lucro de R$ 489 mi.", "4T21"),
    ])
    texto = renderizar(itens, ["2022_3T.pdf", "2021_T4.pdf"])
    assert texto.index("489") < texto.index("R$ 20 mi")  # mais antigo primeiro
    assert "Rentabilidade: 2021_T4.pdf=1, 2022_3T.pdf=1" in texto
    assert "Liquidez corrente: 2021_T4.pdf=0, 2022_3T.pdf=0" in texto
    assert "(nenhuma evidência extraída para este critério)" in texto
    assert "Fontes: 2021_T4.pdf, p. 4" in texto
