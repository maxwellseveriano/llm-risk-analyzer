import json
from unittest.mock import MagicMock

from agents.evidence import (
    interpretar_pagina,
    renderizar_evidencias,
    suporte_na_pagina,
)
from agents.risk_analyzer import RiskAnalyzerAgent

PAGINA_1 = "A empresa registrou lucro líquido de R$ 20,2 milhões no 3T22."


def _resp(*itens):
    return json.dumps({"evidencias": list(itens)}, ensure_ascii=False)


EVIDENCIA_OK = {
    "criterio": "Rentabilidade",
    "informacao": "Lucro líquido de R$ 20,2 milhões no 3T22.",
    "periodo": "3T22",
    "contexto": "Resultado do trimestre.",
    "suporte": "lucro líquido de R$ 20,2 milhões no 3T22",
}


def test_documento_pagina_e_codigo_sao_injetados_pelo_codigo():
    llm = MagicMock()
    llm.predict.side_effect = [_resp(EVIDENCIA_OK), _resp()]
    agente = RiskAnalyzerAgent(llm)
    paginas = [
        {"numero_pagina": 7, "texto": PAGINA_1},
        {"numero_pagina": 8, "texto": "Foto da diretoria."},
    ]

    res = agente.analyze_document("WEG", "2025_1T.pdf", paginas, "D1-")

    ev = res["paginas"][0]["evidencias"][0]
    assert (ev["documento"], ev["numero_pagina"], ev["codigo"]) == (
        "2025_1T.pdf", 7, "D1-E0001")
    assert ev["suporte_verificado"] is True
    assert "--- Página 7 ---" in res["texto_resumo"]
    assert "[D1-E0001]" in res["texto_resumo"]
    assert "Página 8" not in res["texto_resumo"]
    # a página vazia é registrada, não perdida
    assert res["paginas"][1]["vazio"] == 1
    assert len(res["paginas"]) == 2


def test_ausencia_e_suporte_vazio_sao_descartados():
    ausente = {**EVIDENCIA_OK, "informacao": "Não há dados sobre liquidez."}
    sem_suporte = {**EVIDENCIA_OK, "suporte": "VAZIO"}
    criterio_invalido = {**EVIDENCIA_OK, "criterio": "Capex"}
    evid, descartados, erro = interpretar_pagina(
        _resp(EVIDENCIA_OK, ausente, sem_suporte, criterio_invalido), PAGINA_1)
    assert erro is None
    assert len(evid) == 1
    assert descartados == 3


def test_suporte_inventado_e_marcado_nao_verificado():
    inventado = {**EVIDENCIA_OK, "suporte": "a dívida líquida caiu 40% no ano"}
    evid, _, _ = interpretar_pagina(_resp(inventado), PAGINA_1)
    assert evid[0]["suporte_verificado"] is False
    assert "trecho não localizado" in renderizar_evidencias(
        [{**evid[0], "numero_pagina": 1, "codigo": "E1"}])


def test_suporte_com_reticencias_e_acentos():
    assert suporte_na_pagina("lucro liquido ... 3T22", PAGINA_1)


def test_json_invalido_tem_retry_e_registra_erro():
    llm = MagicMock()
    llm.predict.side_effect = ["isso não é json", "ainda não"]
    agente = RiskAnalyzerAgent(llm)
    res = agente.analyze_document(
        "WEG", "a.pdf", [{"numero_pagina": 1, "texto": PAGINA_1}])
    pag = res["paginas"][0]
    assert llm.predict.call_count == 2
    assert pag["erro_parse"] and pag["vazio"] == 0
    assert pag["resposta_bruta"] == "ainda não"


def test_process_document_compatibilidade_sem_evidencias():
    llm = MagicMock()
    llm.predict.return_value = _resp()
    agente = RiskAnalyzerAgent(llm)
    texto = agente.process_document(
        "WEG", "a.pdf", [{"numero_pagina": 1, "texto": "Capa."}])
    assert "Nenhuma evidência financeira" in texto