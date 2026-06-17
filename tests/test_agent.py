import pytest
from unittest.mock import MagicMock
from agents.risk_analyzer import RiskAnalyzerAgent

def test_process_document_com_sucesso():
    # Arrange: Criamos um mock da LLM que responde diferente para cada página
    mock_llm = MagicMock()
    mock_llm.predict.side_effect = [
        "- Lucro líquido aumentou e dívida reduziu.", # Resposta Pág 1
        "VAZIO"                                       # Resposta Pág 2 (Fuga)
    ]
    
    agente = RiskAnalyzerAgent(mock_llm)
    
    # Simulamos o envio de 2 páginas
    paginas = [
        {"numero_pagina": 1, "texto": "A empresa lucrou muito neste trimestre."},
        {"numero_pagina": 2, "texto": "Foto da diretoria sorrindo na fábrica."}
    ]

    # Act
    resultado = agente.process_document("WEG", "2025_1T.pdf", paginas)

    # Assert
    assert "--- Pág 1 ---" in resultado
    assert "- Lucro líquido aumentou" in resultado
    assert "Pág 2" not in resultado # A página 2 deve ter sido ignorada (VAZIO)

def test_process_document_com_texto_vazio():
    # Arrange: LLM decide que todas as páginas são inúteis
    mock_llm = MagicMock()
    mock_llm.predict.return_value = "VAZIO" 
    agente = RiskAnalyzerAgent(mock_llm)
    
    paginas = [{"numero_pagina": 1, "texto": "Apenas capa do relatório."}]

    # Act
    resultado = agente.process_document("WEG", "2025_1T.pdf", paginas)

    # Assert: O código deve retornar a mensagem de segurança padrão
    assert "Nenhum dado financeiro ou de risco relevante" in resultado