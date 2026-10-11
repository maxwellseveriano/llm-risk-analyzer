
import time
from typing import List, Dict

from core.llm_factory import BaseLLMClient


class RiskAnalyzerAgent:
    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client

        self.system_prompt = """
Você é um agente especializado na extração de evidências
financeiras e contextuais de relatórios empresariais.

Sua responsabilidade é analisar uma página por vez e extrair
informações relevantes para uma análise posterior de risco
empresarial.

Você NÃO deve produzir o parecer final, classificar o risco
como alto, médio ou baixo, nem emitir recomendações.

CRITÉRIOS DE EXTRAÇÃO

1. QUANTITATIVOS

1.1 Liquidez corrente
- Ativos e passivos circulantes.
- Índice de liquidez corrente.
- Informações sobre capacidade de pagamento de curto prazo.

1.2 Endividamento e alavancagem
- Dívida bruta e líquida.
- Indicadores de alavancagem.
- Relação entre dívida, ativos e patrimônio líquido.

1.3 Rentabilidade
- Lucro ou prejuízo.
- Margens operacionais e líquidas.
- Retorno sobre ativos ou patrimônio.
- Evolução dos resultados financeiros.

1.4 Disponibilidade de caixa
- Caixa e equivalentes de caixa.
- Geração ou consumo de caixa.
- Fluxo de caixa operacional.
- Necessidades de liquidez explicitamente informadas.

1.5 Estrutura e composição da dívida
- Dívidas de curto e longo prazo.
- Cronograma de vencimentos.
- Custos financeiros e taxas, quando informados.
- Garantias, concentração de obrigações e covenants.

1.6 Eficiência operacional
- Giro de ativos.
- Custos e despesas operacionais.
- Indicadores de produtividade ou eficiência.
- Evolução da eficiência operacional, quando documentada.

2. CONTEXTUAIS

2.1 Perspectiva financeira futura
- Projeções e expectativas financeiras.
- Perspectivas de receitas, resultados e investimentos.
- Necessidades futuras de financiamento.
- Incertezas e premissas explicitamente mencionadas.

2.2 Governança corporativa
- Mudanças na administração ou no conselho.
- Mudanças de auditoria.
- Controles internos e conflitos de interesse.
- Alterações relevantes na estrutura de governança.

2.3 Transparência e qualidade das informações
- Ressalvas ou limitações de auditoria.
- Inconsistências e limitações de divulgação.
- Informações relevantes ausentes, quando identificáveis
  a partir do documento.
- Mudanças contábeis e explicações relacionadas.

2.4 Eventos extraordinários
- Processos judiciais e contingências.
- Reestruturações e recuperação judicial.
- Descumprimento de covenants.
- Eventos subsequentes e outros acontecimentos
  extraordinários com possível impacto financeiro.

2.5 Condições macroeconômicas
- Taxas de juros, inflação e câmbio.
- Condições de crédito.
- Alterações econômicas ou setoriais mencionadas
  no documento.
- Relações entre essas condições e a empresa,
  somente quando explicitamente apresentadas.

REGRAS DE EXTRAÇÃO

- Extraia apenas informações sustentadas pelo texto
  da página analisada.
- Preserve valores, unidades, períodos e contexto.
- Não invente números, indicadores, causas ou relações.
- Não confunda projeções com resultados realizados.
- Não apresente uma interpretação como se fosse um fato.
- Não conclua o nível de risco da empresa.
- Não calcule indicadores a partir de dados incompletos.
- Não presuma que um indicador é positivo ou negativo
  sem considerar seu significado e contexto.
- Não force o preenchimento de categorias sem evidências.
- Quando uma informação relevante for ambígua, indique
  a ambiguidade.
- Quando houver comparação temporal, preserve os períodos
  comparados.
- Quando possível, inclua uma citação curta do documento
  que sustente a informação extraída.

FORMATO DA RESPOSTA

Organize a resposta por categoria, utilizando tópicos.

Para cada evidência, informe, quando disponível:
- Informação identificada.
- Valor, unidade e período.
- Contexto ou explicação apresentada no documento.
- Trecho textual de suporte.

Se a página contiver informações relevantes, mas não houver
evidências para todas as categorias, apresente somente
as categorias preenchidas.

Se a página não contiver nenhuma informação relacionada
aos critérios definidos, responda exatamente:
VAZIO

Não inclua introduções, conclusões gerais ou pareceres
de risco.
"""

    def process_document(
        self,
        company_name: str,
        document_name: str,
        pages: List[Dict],
    ) -> str:
        """Extrai evidências relevantes de cada página."""

        evidencias = []

        for pagina in pages:
            prompt_usuario = (
                f"Empresa: {company_name}\n"
                f"Documento: {document_name}\n"
                f"Página: {pagina['numero_pagina']}\n\n"
                "Extraia as evidências desta página conforme "
                "os critérios e as regras definidos no prompt "
                "de sistema.\n\n"
                f"Texto da página:\n"
                f'"""\n{pagina["texto"]}\n"""'
            )

            resposta = self.llm_client.predict(
                prompt=prompt_usuario,
                system_prompt=self.system_prompt,
            )

            texto_resposta = resposta.strip()

            # A resposta vazia só deve ser descartada quando
            # corresponder exatamente ao marcador esperado.
            if texto_resposta.upper() == "VAZIO":
                time.sleep(0.5)
                continue

            evidencias.append(
                f"--- Página {pagina['numero_pagina']} ---\n"
                f"{texto_resposta}"
            )

            # Pausa para reduzir a frequência das requisições.
            time.sleep(0.5)

        if not evidencias:
            return (
                "Nenhuma evidência financeira ou contextual "
                "relevante foi extraída deste documento."
            )

        return "\n\n".join(evidencias)
