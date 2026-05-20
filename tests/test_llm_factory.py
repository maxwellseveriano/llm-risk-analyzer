import pytest
from unittest.mock import MagicMock, patch

from core.llm_factory import ApiClient, LLMFactory, OllamaClient


def test_get_client_returns_ollama_client():
    config = {"active_provider": "ollama", "ollama": {"model": "llama2"}}

    client = LLMFactory.get_client(config)

    assert isinstance(client, OllamaClient)


def test_get_client_returns_api_client_for_openai():
    config = {"active_provider": "openai", "openai": {"model": "gpt-4"}}

    client = LLMFactory.get_client(config)

    assert isinstance(client, ApiClient)


def test_get_client_raises_for_unknown_provider():
    with pytest.raises(ValueError, match="Provedor desconhecido"):
        LLMFactory.get_client({"active_provider": "unknown"})


@patch("core.llm_factory.ollama")
def test_ollama_client_predict_calls_ollama_chat(mock_ollama_module):
    mock_response = MagicMock()
    mock_response.text = "Resposta do Ollama"
    mock_client = MagicMock()
    mock_client.chat.return_value = mock_response
    mock_ollama_module.Ollama.return_value = mock_client

    client = OllamaClient({"model": "llama2"})
    result = client.predict("Olá", system_prompt="Contexto")

    mock_client.chat.assert_called_once_with(
        model="llama2",
        messages=[
            {"role": "system", "content": "Contexto"},
            {"role": "user", "content": "Olá"},
        ],
    )
    assert result == "Resposta do Ollama"


@patch("core.llm_factory.openai")
def test_api_client_predict_calls_openai_chatcompletion(mock_openai):
    mock_openai.ChatCompletion.create.return_value = {
        "choices": [
            {"message": {"content": "Resposta do OpenAI"}}
        ]
    }

    client = ApiClient({"model": "gpt-3.5-turbo"})
    result = client.predict("Teste", system_prompt="Contexto")

    mock_openai.ChatCompletion.create.assert_called_once_with(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "Contexto"},
            {"role": "user", "content": "Teste"},
        ],
        temperature=0.0,
    )
    assert result == "Resposta do OpenAI"
