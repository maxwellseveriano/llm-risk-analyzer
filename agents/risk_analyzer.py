from typing import List, Dict
from core.llm_factory import BaseLLMClient

class RiskAnalyzerAgent:
    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client
        # Engenharia de prompt embutida no agente
        self.system_prompt = (
            "Você é um analista financeiro sênior especializado em risco de crédito corporativo e reestruturação. "
            "Seu objetivo é analisar trechos de relatórios financeiros e extrair conclusões objetivas sobre a "
            "saúde da empresa. Foque em: endividamento, geração de caixa (EBITDA), lucro líquido e riscos legais "
            "(como recuperação judicial). "
            "Responda em formato de bullet points, seja conciso e baseie-se estritamente nos dados fornecidos."
        )

    def analyze(self, company_name: str, document_name: str, extracted_text: str) -> str:
        """Envia um único documento para o LLM analisar."""
        if not extracted_text.strip():
            return "Nenhum texto relevante com as palavras-chave foi encontrado neste documento."

        prompt_usuario = (
            f"Empresa: {company_name}\n"
            f"Documento de Origem: {document_name}\n"
            f"Trechos extraídos:\n"
            f'"""\n{extracted_text}\n"""\n\n'
            "Com base apenas nos trechos acima, faça sua análise de risco."
        )

        return self.llm_client.predict(prompt=prompt_usuario, system_prompt=self.system_prompt)

    def process_all(self, ingested_data: List[Dict]) -> List[Dict]:
        """Recebe a lista de dados do DataIngestion e processa a análise para todos."""
        results = []
        
        for item in ingested_data:
            analysis_text = self.analyze(
                company_name=item["empresa"],
                document_name=item["documento"],
                extracted_text=item["texto_extraido_filtrado"]
            )
            
            results.append({
                "empresa": item["empresa"],
                "documento": item["documento"],
                "analise_risco": analysis_text
            })
            
        return results