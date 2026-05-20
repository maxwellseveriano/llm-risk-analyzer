from abc import ABC, abstractmethod
from typing import Dict
import ollama
from openai import OpenAI

class BaseLLMClient(ABC):
    @abstractmethod
    def predict(self, prompt: str, system_prompt: str = None) -> str:
        """Contrato abstrato para envio de prompts para qualquer LLM."""
        pass

class OllamaClient(BaseLLMClient):
    def __init__(self, llm_config: Dict):
        # Mapeia as configurações vindas do YAML
        self.model_name = llm_config.get("model_name", "llama3")
        self.temperature = llm_config.get("temperature", 0.1)
        
    def predict(self, prompt: str, system_prompt: str = None) -> str:
        """Implementação usando a API oficial e moderna do Ollama Python SDK."""
        options = {"temperature": self.temperature}
        messages = []
        
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        # Chamada direta ao módulo de acordo com a documentação atualizada
        resposta = ollama.chat(
            model=self.model_name, 
            messages=messages, 
            options=options
        )
        return resposta["message"]["content"]

class ApiClient(BaseLLMClient):
    def __init__(self, llm_config: Dict):
        self.model_name = llm_config.get("model_name", "gpt-4o-mini")
        self.temperature = llm_config.get("temperature", 0.1)
        api_key = llm_config.get("api_key", "")
        # Inicializa o cliente oficial da OpenAI
        self.client = OpenAI(api_key=api_key)
        
    def predict(self, prompt: str, system_prompt: str = None) -> str:
        """Implementação padrão para chamadas de API comercial da OpenAI."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        completion = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            temperature=self.temperature
        )
        return completion.choices[0].message.content

class LLMFactory:
    @staticmethod
    def get_client(config: Dict) -> BaseLLMClient:
        """Fábrica estática que decide qual provedor instanciar baseado no config.yml."""
        llm_config = config.get("llm", {})
        provider = llm_config.get("active_provider", "ollama").lower()
        
        if provider == "ollama":
            return OllamaClient(llm_config.get("ollama", {}))
        elif provider == "api":
            return ApiClient(llm_config.get("api", {}))
        else:
            raise ValueError(f"Provedor de LLM desconhecido configurado: {provider}")