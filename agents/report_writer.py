from typing import List, Dict
from core.llm_factory import BaseLLMClient

class ReportWriterAgent:
    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client
        self.system_prompt = (
            "Você é um Diretor Financeiro (CFO) responsável por escrever relatórios executivos. "
            "Você receberá notas técnicas de um analista sobre uma ou mais empresas. "
            "Seu trabalho é consolidar essas notas em um 'Parecer Executivo Final' coeso, em formato de texto corrido "
            "(sem ser apenas uma lista de tópicos), destacando a gravidade da situação e uma conclusão geral."
        )

    def generate_executive_summary(self, analyses: List[Dict]) -> str:
        """Pega todas as análises individuais e gera um relatório único."""
        if not analyses:
            return "Nenhuma análise disponível para gerar relatório."

        # Junta todas as análises feitas pelo Agente 1 em um grande texto para o Agente 2 ler
        contexto_consolidado = ""
        for item in analyses:
            contexto_consolidado += f"\n--- Empresa: {item['empresa']} (Doc: {item['documento']}) ---\n"
            contexto_consolidado += f"{item['analise_risco']}\n"

        prompt_usuario = (
            "Aqui estão as análises de risco levantadas pela equipe:\n\n"
            f"{contexto_consolidado}\n\n"
            "Escreva o Parecer Executivo Final consolidando o cenário de risco dessas empresas."
        )

        return self.llm_client.predict(prompt=prompt_usuario, system_prompt=self.system_prompt)