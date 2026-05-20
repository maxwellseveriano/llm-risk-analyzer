import pytest
from unittest.mock import patch, MagicMock
from core.llm_factory import LLMFactory, OllamaClient, ApiClient

@pytest.fixture
def base_config():
    """Configuração mockada simulando o arquivo config.yml."""
    return {
        "llm": {
            "active_provider": "ollama",
            "ollama": {"model_name": "llama3", "temperature": 0.1},
            "api": {"model_name": "gpt-4o-mini", "temperature": 0.1, "api_key": "mock-key"}
        }
    }

def test_factory_deve_retornar_instancia_ollama(base_config):
    client = LLMFactory.get_client(base_config)
    assert isinstance(client, OllamaClient)

def test_factory_deve_retornar_instancia_api(base_config):
    base_config["llm"]["active_provider"] = "api"
    client = LLMFactory.get_client(base_config)
    assert isinstance(client, ApiClient)

@patch("ollama.chat")
def test_ollama_client_predict_sucesso(mock_ollama_chat, base_config):
    # Simula o dicionário exato que a biblioteca do Ollama retorna
    mock_ollama_chat.return_value = {
        "message": {"content": "Resultado do modelo local isolado por mock."}
    }
    
    client = LLMFactory.get_client(base_config)
    resultado = client.predict("Prompt de teste", system_prompt="Contexto")
    
    assert resultado == "Resultado do modelo local isolado por mock."
    mock_ollama_chat.assert_called_once()

@patch("core.llm_factory.OpenAI")
def test_api_client_predict_sucesso(mock_openai_class, base_config):
    base_config["llm"]["active_provider"] = "api"
    
    # Monta a árvore de objetos falsos necessária para simular o retorno da OpenAI
    mock_client_instance = MagicMock()
    mock_openai_class.return_value = mock_client_instance
    
    mock_completion = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = "Resultado da API comercial isolado por mock."
    mock_completion.choices = [mock_choice]
    mock_client_instance.chat.completions.create.return_value = mock_completion
    
    client = LLMFactory.get_client(base_config)
    resultado = client.predict("Prompt de teste")
    
    assert resultado == "Resultado da API comercial isolado por mock."