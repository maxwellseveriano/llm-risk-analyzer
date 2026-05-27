from typing import List, Dict
from core.llm_factory import BaseLLMClient

class ReportWriterAgent:
    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client
        self.system_prompt = (
            "Você é um Diretor de Risco de Crédito (Chief Risk Officer - CRO) em um grande banco de atacado. "
            "Seu trabalho é pegar os insumos do analista e redigir um Parecer de Crédito Executivo de alto nível. "
            "Siga OBRIGATORIAMENTE estas regras de negócio:\n\n"
            "1. PROIBIÇÃO DE JARGÕES VAGOS: Não use frases clichê como 'panorama complexo e evolutivo' ou 'situação delicada'. Seja matemático e factual.\n"
            "2. ISOLAMENTO DE HIPÓTESES: Se o analista mencionar que NÃO há dados sobre processos ou recuperação judicial, não invente cenários catastróficos hipotéticos. Apenas relate a ausência de passivos.\n"
            "3. ESTRUTURAÇÃO DO PARECER: Divida o texto estritamente nas seguintes seções:\n"
            "   - SUMÁRIO EXECUTIVO: Um resumo de 3 linhas sobre a situação de crédito da empresa.\n"
            "   - ANÁLISE EVOLUTIVA: Como a empresa se comportou ao longo dos trimestres avaliados (cruze os dados se houver melhora ou piora).\n"
            "   - PRINCIPAIS GATILHOS DE RISCO: Fatores específicos que exigem monitoramento.\n"
            "   - CONCLUSÃO & CATEGORIZAÇÃO: Defina claramente a classificação de risco da empresa.\n\n"
            "4. MATRIZ DE CATEGORIZAÇÃO OBRIGATÓRIA (Adicione no final da Conclusão):\n"
            "   Deverá conter um campo chamado 'SCORE DE RISCO FINANCEIRO' de 1 a 5 (onde 1 é Risco Mínimo/Excelente e 5 é Risco Crítico/Insolvência) "
            "e uma 'CLASSIFICAÇÃO DE CRÉDITO (RATING)' variando de 'Baixo Risco (AAA)', 'Médio Risco (BBB)' até 'Alto Risco (C)'."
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