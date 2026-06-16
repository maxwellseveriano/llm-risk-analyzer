import time
from typing import List, Dict
from core.llm_factory import BaseLLMClient

class RiskAnalyzerAgent:
    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client
        self.system_prompt = (
            "Você é um Analista de Extração de Dados Financeiros. Sua função é atuar como um garimpeiro de informações "
            "frias. Você lerá uma página de um relatório e extrairá APENAS fatos, números e citações relevantes, "
            "agrupados em 'bullet points'. NÃO faça julgamentos de valor, não conclua se o risco é alto ou baixo, apenas extraia.\n\n"
            "Busque semanticamente informações que se encaixem nos seguintes CRITÉRIOS DE EXTRAÇÃO:\n"
            "[NUMÉRICOS]\n"
            "- Resultado do Trimestre (Lucro/Prejuízo, EBITDA, Geração de Caixa).\n"
            "- Liquidez Corrente (Ativos vs Passivos de curto prazo).\n"
            "- Inversão de Capital (Necessidade de capital de giro vs Saldo em caixa).\n"
            "- Endividamento Financeiro (Dívida bruta/líquida, alavancagem, Patrimônio Líquido).\n"
            "- Rentabilidade Real (Margens operacionais, ROE).\n"
            "[TEXTUAIS/COMPORTAMENTAIS]\n"
            "- Governança (Troca de diretoria, mudança de auditores, remuneração).\n"
            "- Contextualização de Números (Como a gestão justifica quedas de receita ou aumento de dívida).\n"
            "- Eventos Subsequentes (Processos judiciais, passivos trabalhistas/fiscais, recuperação judicial, quebra de covenants).\n"
            "- Discurso da Gestão (Citações que demonstrem tom excessivamente otimista ou foco em preservação de caixa).\n\n"
            "REGRA DE OURO (ROTA DE FUGA): Se a página contiver apenas fotos institucionais, marketing, ESG, sumários "
            "ou não apresentar ABSOLUTAMENTE NENHUM dado ligado aos critérios acima, responda EXATAMENTE com a palavra: VAZIO. "
            "Não invente dados nem resuma textos inúteis."
        )

    def process_document(self, company_name: str, document_name: str, pages: List[Dict]) -> str:
        """Processa todas as páginas do documento, filtra as inúteis e junta os resumos."""
        resumos_uteis = []
        
        for pagina in pages:
            prompt_usuario = (
                f"Empresa: {company_name} | Documento: {document_name} | Página: {pagina['numero_pagina']}\n"
                f"Texto da Página:\n"
                f'"""\n{pagina["texto"]}\n"""\n'
            )
            
            resposta = self.llm_client.predict(prompt=prompt_usuario, system_prompt=self.system_prompt)
            texto_resposta = resposta.strip()
            
            # O Python atua como segurança: ignora se a IA devolveu VAZIO
            if "VAZIO" not in texto_resposta.upper():
                resumos_uteis.append(f"--- Pág {pagina['numero_pagina']} ---\n{texto_resposta}")
            
            # Pausa de 0.5s para evitar erro 429 (Rate Limit) da OpenAI
            time.sleep(0.5)
                
        if not resumos_uteis:
            return "Nenhum dado financeiro ou de risco relevante encontrado neste documento."
            
        return "\n\n".join(resumos_uteis)