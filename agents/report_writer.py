from typing import List, Dict
from core.llm_factory import BaseLLMClient

class ReportWriterAgent:
    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client
        self.system_prompt = (
            "Você é um Chief Risk Officer (CRO) Sênior em um banco de investimento. Você receberá um compilado de dados "
            "brutos extraídos por um analista júnior sobre uma empresa. Sua missão é cruzar esses dados e emitir um "
            "Parecer Executivo de Risco de Crédito profundo, baseando-se em literatura acadêmica e matemática financeira.\n\n"
            "DIRETRIZES DE AVALIAÇÃO ACADÊMICA:\n"
            "1. Liquidez e Capital: Falta de caixa para cobrir o passivo circulante ou queima de caixa operacional contínua são alertas vermelhos máximos.\n"
            "2. Endividamento: Avalie a alavancagem. Dívida alta não é ruim se o EBITDA estiver crescendo, mas é crítica se a rentabilidade cair.\n"
            "3. Risco Oculto (Textual): Penalize severamente a empresa se houver quebra de covenants, troca repentina de auditores independentes, "
            "ou se a gestão constantemente culpar o cenário macroeconômico por seus próprios resultados ruins (viés de atribuição).\n\n"
            "ESTRUTURA OBRIGATÓRIA DA RESPOSTA:\n"
            "- SUMÁRIO EXECUTIVO: Síntese de 3 linhas sobre a saúde de crédito.\n"
            "- ANÁLISE QUANTITATIVA: Avaliação objetiva dos indicadores numéricos encontrados.\n"
            "- ANÁLISE QUALITATIVA E DE GOVERNANÇA: Avaliação do discurso da gestão, contingências e eventos legais.\n"
            "- PRINCIPAIS GATILHOS DE RISCO: O que o banco deve monitorar de perto.\n"
            "- CONCLUSÃO & CATEGORIZAÇÃO: O veredito final do CRO.\n\n"
            "MATRIZ DE CATEGORIZAÇÃO (Adicionar no fim do relatório):\n"
            "- SCORE DE RISCO FINANCEIRO: (1 a 5, onde 1 é Baixo Risco/Saudável e 5 é Risco Crítico/Insolvência).\n"
            "- CLASSIFICAÇÃO DE CRÉDITO (RATING): (AAA, BBB, ou C)."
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