
import time
from typing import List, Dict

from agents.evidence import interpretar_pagina, renderizar_evidencias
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
- Capacidade de pagamento de curto prazo.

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
- Evolução da eficiência operacional documentada.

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
- Informações relevantes ausentes, quando identificáveis.
- Mudanças contábeis e explicações relacionadas.

2.4 Eventos extraordinários
- Processos judiciais e contingências.
- Reestruturações e recuperação judicial.
- Descumprimento de covenants.
- Eventos subsequentes com possível impacto financeiro.

2.5 Condições macroeconômicas
- Taxas de juros, inflação e câmbio.
- Condições de crédito.
- Alterações econômicas ou setoriais mencionadas.
- Relações com a empresa somente quando explicitamente
  apresentadas no documento.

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
  a ambiguidade de forma breve.
- Quando houver comparação temporal, preserve os períodos.
- Quando possível, inclua uma citação curta do documento
  que sustente a informação extraída.

CONTEXTO DAS EVIDÊNCIAS

Para cada evidência extraída, inclua um breve contexto
que ajude a compreender seu significado no documento.

- O contexto serve para explicar o motivo da evidência, 
  principalmente quando não for óbvio a partir do dado ou fato.
- Utilize, preferencialmente, entre 5 e 20 palavras
  para o contexto.
- Priorize explicações diretamente relacionadas ao dado,
  ao evento ou à situação descrita.
- Não repita o valor ou o fato com outras palavras.
- Não produza análises extensas, conclusões gerais
  ou recomendações.
- Não infira causas, consequências ou tendências que
  não sejam sustentadas pelo documento.
- Se o documento já explicar claramente a relevância
  da informação, sintetize essa explicação.
- Se não houver base suficiente para contextualizar,
  informe apenas o fato e não invente uma explicação.

FORMATO DA RESPOSTA

Responda SOMENTE com um objeto JSON válido, sem Markdown e sem
texto antes ou depois, neste formato:

{
  "evidencias": [
    {
      "criterio": "nome exato de um dos 11 critérios acima",
      "informacao": "fato ou dado extraído, com valores, unidades e períodos",
      "periodo": "período a que o dado se refere (ex.: 3T22) ou null",
      "contexto": "explicação breve do significado ou da relevância",
      "suporte": "trecho curto e LITERAL da página que sustenta a evidência"
    }
  ]
}

Regras do formato:
- "criterio" deve ser exatamente um destes nomes: Liquidez corrente,
  Endividamento e alavancagem, Rentabilidade, Disponibilidade de caixa,
  Estrutura e composição da dívida, Eficiência operacional,
  Perspectiva financeira futura, Governança corporativa,
  Transparência e qualidade das informações, Eventos extraordinários,
  Condições macroeconômicas.
- "suporte" deve ser copiado do texto da página, sem alterações.
- Inclua APENAS evidências presentes na página. NÃO crie itens para
  declarar ausência de informação (por exemplo, "Não há dados sobre...").
- NÃO inclua número de página nem nome de documento; o sistema os
  associa automaticamente.
- Se a página não contiver nenhuma informação relacionada aos critérios
  definidos, responda exatamente: {"evidencias": []}

O exemplo abaixo é apenas ilustrativo. Não utilize seus valores
ou seu conteúdo como evidências reais.

{"evidencias": [{"criterio": "Liquidez corrente", "informacao": "Índice de 0,85 no exercício de 2025.", "periodo": "2025", "contexto": "Compara ativos circulantes com obrigações de curto prazo.", "suporte": "Ativos circulantes inferiores aos passivos circulantes."}]}

Não inclua introduções, conclusões gerais ou pareceres
de risco.
"""

    def _chamar_pagina(self, company_name: str, document_name: str, pagina: Dict):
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
        return self.llm_client.predict(
            prompt=prompt_usuario,
            system_prompt=self.system_prompt,
        )

    def analyze_document(
        self,
        company_name: str,
        document_name: str,
        pages: List[Dict],
        codigo_prefixo: str = "",
        max_tentativas: int = 2,
    ) -> Dict:
        """Extrai evidências estruturadas de cada página.

        Retorna um dicionário com:
          - "paginas": uma entrada por página enviada ao LLM (inclusive as
            vazias), com resposta bruta, flag `vazio`, erro de parse,
            itens descartados e `evidencias` (com documento/página/código
            injetados pelo código, não pelo modelo);
          - "texto_resumo": evidências reais renderizadas para o agente 2.
        """
        resultado_paginas = []
        todas = []
        contador = 0

        for pagina in pages:
            numero = pagina["numero_pagina"]
            bruta = ""
            evidencias, descartados, erro = [], 0, None

            for tentativa in range(max_tentativas):
                try:
                    bruta = self._chamar_pagina(company_name, document_name, pagina)
                except Exception as exc:  # falha de API não aborta o documento
                    bruta = ""
                    erro = f"{type(exc).__name__}: {exc}"
                    time.sleep(0.5)
                    continue
                evidencias, descartados, erro = interpretar_pagina(
                    bruta, pagina["texto"]
                )
                if erro is None:
                    break

            for ev in evidencias:
                contador += 1
                ev["numero_pagina"] = numero
                ev["documento"] = document_name
                ev["codigo"] = f"{codigo_prefixo}E{contador:04d}"
            todas.extend(evidencias)

            resultado_paginas.append(
                {
                    "numero_pagina": numero,
                    "texto_pagina": pagina["texto"],
                    "resposta_bruta": bruta,
                    "vazio": 1 if (erro is None and not evidencias) else 0,
                    "erro_parse": erro,
                    "itens_descartados": descartados,
                    "evidencias": evidencias,
                }
            )
            time.sleep(0.5)

        if todas:
            texto = renderizar_evidencias(todas)
        else:
            texto = (
                "Nenhuma evidência financeira ou contextual "
                "relevante foi extraída deste documento."
            )
        return {"paginas": resultado_paginas, "texto_resumo": texto}

    def process_document(
        self,
        company_name: str,
        document_name: str,
        pages: List[Dict],
    ) -> str:
        """Compatibilidade: devolve só o texto renderizado."""
        return self.analyze_document(company_name, document_name, pages)[
            "texto_resumo"
        ]
