from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

try:
    import ollama
except ImportError:  # pragma: no cover
    ollama = None

try:
    import openai
except ImportError:  # pragma: no cover
    openai = None


class BaseLLMClient(ABC):
    @abstractmethod
    def predict(self, prompt: str, system_prompt: str = None) -> str:
        """Gera uma resposta de linguagem natural a partir de um prompt."""
        raise NotImplementedError


class OllamaClient(BaseLLMClient):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}

    def predict(self, prompt: str, system_prompt: str = None) -> str:
        if ollama is None:
            raise ImportError("A biblioteca 'ollama' não está instalada.")

        model = self.config.get("model", "llama2")
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        client = ollama.Ollama()
        response = client.chat(model=model, messages=messages)

        if hasattr(response, "text"):
            return response.text.strip()

        if isinstance(response, dict):
            return response.get("text", "").strip()

        return str(response).strip()


class ApiClient(BaseLLMClient):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}

    def predict(self, prompt: str, system_prompt: str = None) -> str:
        if openai is None:
            raise ImportError("A biblioteca 'openai' não está instalada.")

        if api_key := self.config.get("api_key"):
            openai.api_key = api_key

        model = self.config.get("model", "gpt-3.5-turbo")
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = openai.ChatCompletion.create(
            model=model,
            messages=messages,
            temperature=self.config.get("temperature", 0.0),
        )

        choice = response["choices"][0]
        message = choice.get("message", {})
        return message.get("content", "").strip()


class LLMFactory:
    @staticmethod
    def get_client(config: Dict[str, Any]) -> BaseLLMClient:
        provider = (config or {}).get("active_provider")

        if not provider:
            raise ValueError("A configuração deve conter 'active_provider'.")

        provider_value = provider.strip().lower()

        if provider_value == "ollama":
            return OllamaClient(config.get("ollama", {}))

        if provider_value in {"openai", "api"}:
            return ApiClient(config.get("openai", {}))

        raise ValueError(
            f"Provedor desconhecido '{provider}'. Escolha 'ollama' ou 'openai'."
        )
