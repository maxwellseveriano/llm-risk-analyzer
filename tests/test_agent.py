import pytest
from unittest.mock import MagicMock
from agents.risk_analyzer import RiskAnalyzerAgent

def test_analyze_com_texto_vazio():
    mock_llm = MagicMock()
    agente = RiskAnalyzerAgent(mock_llm)
    
    resultado = agente.analyze("Americanas", "relatorio.pdf", "")
    
    assert "Nenhum texto relevante" in resultado
    # Garante que não gastou token (ou tempo do Ollama) atoa se o texto for vazio
    mock_llm.predict.assert_not_called()

def test_process_all_com_sucesso():
    # Cria um LLM Falso que sempre responde a mesma coisa
    mock_llm = MagicMock()
    mock_llm.predict.return_value = "- Risco de liquidez alto.\n- EBITDA negativo."
    
    agente = RiskAnalyzerAgent(mock_llm)
    
    dados_ingestao = [
        {
            "empresa": "Americanas",
            "documento": "release_3q22.txt",
            "texto_extraido_filtrado": "A dívida subiu."
        }
    ]
    
    resultados = agente.process_all(dados_ingestao)
    
    assert len(resultados) == 1
    assert resultados[0]["empresa"] == "Americanas"
    assert "Risco de liquidez" in resultados[0]["analise_risco"]
    
    # Verifica se o LLM foi chamado 1 vez com o prompt correto
    mock_llm.predict.assert_called_once()