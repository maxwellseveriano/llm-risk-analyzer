
import json
from typing import Any, Dict, List, Optional

from core.llm_factory import BaseLLMClient


class ReportWriterAgent:
    """Avalia evidências extraídas e produz um parecer de risco rastreável."""

    CRITERIA = [
        "Liquidez corrente",
        "Endividamento e alavancagem",
        "Rentabilidade",
        "Disponibilidade de caixa",
        "Estrutura e composição da dívida",
        "Eficiência operacional",
        "Perspectiva financeira futura",
        "Governança corporativa",
        "Transparência e qualidade das informações",
        "Eventos extraordinários",
        "Condições macroeconômicas",
    ]

    VALID_LABELS = {
        "POSITIVO",
        "NEUTRO",
        "NEGATIVO",
        "NÃO EVIDENCIADO",
    }

    # Limite inicial para experimentação; deve ser validado.
    MIN_EVALUABLE_CRITERIA = 4

    SYSTEM_PROMPT = """
Você é o ReportWriterAgent, responsável por avaliar evidências financeiras
e contextuais extraídas pelo RiskAnalyzerAgent e elaborar um parecer de risco.

Avalie exatamente os 11 critérios apresentados no prompt do usuário.
Para cada critério, retorne:
- criterio: nome exato do critério;
- classificacao: POSITIVO, NEUTRO, NEGATIVO ou NÃO EVIDENCIADO;
- justificativa: explicação objetiva baseada nas evidências;
- evidencias: lista de objetos contendo descricao, documento e pagina,
  quando essas informações estiverem disponíveis.

Não invente informações, valores, páginas, documentos ou citações.
Não utilize conhecimento externo sobre a empresa.
Não confunda ausência de evidência com evidência positiva.
Não classifique como confirmado um evento documentado apenas como suspeita.

Retorne também:
- eventos_nocaute: lista de objetos com tipo, confirmado e evidencias;
- limitacoes: lista de lacunas, contradições ou insuficiências relevantes.

Considere como eventos de nocaute:
1. Recuperação judicial ou falência efetivamente documentada.
2. Incerteza relevante sobre continuidade operacional explicitamente documentada.
3. Quebra de covenant financeiro confirmada.
4. Inadimplência, default ou incapacidade relevante de honrar obrigações.
5. Patrimônio líquido negativo sustentado por evidência explícita ou cálculo
   a partir de valores consistentes.
6. Fraude contábil material confirmada por evidência documental.

Não considere uma suspeita como evento confirmado.
Não calcule score nem escolha a classe final: isso será feito pelo código.

Retorne exclusivamente JSON válido, sem Markdown, com esta estrutura:
{
  "criterios": [
    {
      "criterio": "Liquidez corrente",
      "classificacao": "NÃO EVIDENCIADO",
      "justificativa": "Justificativa baseada nas evidências.",
      "evidencias": [
        {
          "descricao": "Descrição factual",
          "documento": "Documento ou null",
          "pagina": 1
        }
      ]
    }
  ],
  "eventos_nocaute": [
    {
      "tipo": "Tipo de evento",
      "confirmado": false,
      "evidencias": [
        {
          "descricao": "Evidência documental",
          "documento": "Documento ou null",
          "pagina": 1
        }
      ]
    }
  ],
  "limitacoes": []
}
"""

    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client

    @staticmethod
    def _parse_json(response: str) -> Dict[str, Any]:
        """Converte a resposta do modelo em JSON, sem aceitar texto arbitrário."""
        text = response.strip()

        # Remove cercas Markdown, caso o modelo as produza indevidamente.
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)

        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("A resposta do modelo deve ser um objeto JSON.")
        return data

    def _validate_criteria(
        self, data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Valida a presença e a classificação dos 11 critérios."""
        items = data.get("criterios")
        if not isinstance(items, list):
            raise ValueError("Campo 'criterios' ausente ou inválido.")

        by_name = {}
        for item in items:
            if not isinstance(item, dict):
                continue

            name = item.get("criterio")
            label = item.get("classificacao")

            if name not in self.CRITERIA:
                continue
            if name in by_name:
                raise ValueError(f"Critério duplicado: {name}")
            if label not in self.VALID_LABELS:
                raise ValueError(
                    f"Classificação inválida para {name}: {label}"
                )

            if not isinstance(item.get("justificativa"), str):
                raise ValueError(
                    f"Justificativa ausente para o critério: {name}"
                )

            evidencias = item.get("evidencias", [])
            if not isinstance(evidencias, list):
                raise ValueError(
                    f"Evidências inválidas para o critério: {name}"
                )

            item["evidencias"] = evidencias
            by_name[name] = item

        missing = [name for name in self.CRITERIA if name not in by_name]
        if missing:
            raise ValueError(
                "O modelo não avaliou todos os critérios: "
                + ", ".join(missing)
            )

        return [by_name[name] for name in self.CRITERIA]

    @staticmethod
    def _score_from_ratio(ratio: float) -> int:
        """Aplica as faixas experimentais definidas no projeto."""
        if ratio <= 0.10:
            return 1
        if ratio <= 0.30:
            return 2
        if ratio <= 0.50:
            return 3
        if ratio <= 0.70:
            return 4
        return 5

    def _calculate_risk(
        self,
        criteria: List[Dict[str, Any]],
        events: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Calcula o score e aplica nocaute apenas a eventos confirmados."""
        evaluable = [
            item for item in criteria
            if item["classificacao"] != "NÃO EVIDENCIADO"
        ]
        negatives = [
            item for item in evaluable
            if item["classificacao"] == "NEGATIVO"
        ]

        confirmed_events = [
            event for event in events
            if isinstance(event, dict)
            and event.get("confirmado") is True
            and isinstance(event.get("evidencias"), list)
            and len(event["evidencias"]) > 0
        ]

        if confirmed_events:
            score = 5
            status = "CLASSIFICADO POR REGRA DE NOCAUTE"
            ratio = (
                len(negatives) / len(evaluable)
                if evaluable else None
            )
        elif len(evaluable) < self.MIN_EVALUABLE_CRITERIA:
            score = None
            status = "INCONCLUSIVO: EVIDÊNCIAS INSUFICIENTES"
            ratio = (
                len(negatives) / len(evaluable)
                if evaluable else None
            )
        else:
            ratio = len(negatives) / len(evaluable)
            score = self._score_from_ratio(ratio)
            status = "CLASSIFICADO PELA PONTUAÇÃO AGREGADA"

        classes = {
            1: "Baixo",
            2: "Moderado",
            3: "Elevado",
            4: "Muito elevado",
            5: "Crítico",
        }

        return {
            "score": score,
            "classe": classes.get(score) if score is not None else None,
            "status": status,
            "criterios_avaliaveis": len(evaluable),
            "criterios_negativos": len(negatives),
            "proporcao_negativa": ratio,
            "nocaute_aplicado": bool(confirmed_events),
            "eventos_nocaute_confirmados": confirmed_events,
        }

    def generate_executive_summary(
        self, analyses: List[Dict[str, Any]]
    ) -> str:
        """Gera um parecer consolidado por empresa, sem misturar entidades."""
        if not analyses:
            return "Nenhuma evidência disponível para gerar parecer."

        empresa = analyses[0].get("empresa", "Empresa não identificada")
        reports = []
        evidence_sections = []
        documents = []

        for item in analyses:
            documento = item.get("documento", "Documento não identificado")
            evidence_text = item.get("analise_risco", "")
            documents.append(documento)

            if isinstance(evidence_text, str) and evidence_text.strip():
                evidence_sections.append(
                    f"DOCUMENTO DE REFERÊNCIA: {documento}\n"
                    f"EVIDÊNCIAS EXTRAÍDAS:\n{evidence_text}"
                )

        if not evidence_sections:
            return (
                f"EMPRESA: {empresa}\n"
                "Classificação inconclusiva: não foram fornecidas "
                "evidências para avaliação."
            )

        joined_evidence = "\n\n".join(evidence_sections)
        user_prompt = f"""
Empresa: {empresa}
Documentos de referência: {", ".join(documents)}

EVIDÊNCIAS EXTRAÍDAS PELO RiskAnalyzerAgent:
{joined_evidence}

Avalie os 11 critérios abaixo, sem utilizar informações externas:
{json.dumps(self.CRITERIA, ensure_ascii=False)}

Retorne o JSON no formato especificado pelo prompt de sistema.
"""

        raw = self.llm_client.predict(
            prompt=user_prompt,
            system_prompt=self.SYSTEM_PROMPT,
        )

        try:
            data = self._parse_json(raw)
            criteria = self._validate_criteria(data)

            events = data.get("eventos_nocaute", [])
            if not isinstance(events, list):
                raise ValueError("Campo 'eventos_nocaute' inválido.")

            risk = self._calculate_risk(criteria, events)
            report = self._render_report(
                empresa=empresa,
                documento=", ".join(documents),
                criteria=criteria,
                source_data=data,
                risk=risk,
            )
            reports.append(report)

        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            # Não inventa uma classificação quando a saída é inválida.
            reports.append(
                f"EMPRESA: {empresa}\n"
                f"DOCUMENTO: {', '.join(documents)}\n"
                "CLASSIFICAÇÃO: INCONCLUSIVA\n"
                "Motivo: não foi possível validar a saída estruturada "
                f"do modelo ({exc}). É necessária nova tentativa ou "
                "revisão da resposta."
            )

        return "\n\n" + ("\n\n" + "=" * 72 + "\n\n").join(reports)

    def _render_report(
        self,
        empresa: str,
        documento: str,
        criteria: List[Dict[str, Any]],
        source_data: Dict[str, Any],
        risk: Dict[str, Any],
    ) -> str:
        """Monta o relatório com score calculado pelo código."""
        lines = [
            f"PARECER DE RISCO — {empresa}",
            f"Documento(s) de referência: {documento}",
            "",
            "1. CLASSIFICAÇÃO FINAL",
            f"Status: {risk['status']}",
            f"Score: {risk['score'] if risk['score'] is not None else 'Não atribuído'}",
            f"Classe: {risk['classe'] or 'Inconclusiva'}",
            f"Critérios avaliáveis: {risk['criterios_avaliaveis']}/11",
            f"Critérios negativos: {risk['criterios_negativos']}",
        ]

        ratio = risk["proporcao_negativa"]
        lines.append(
            "Proporção negativa: "
            + (f"{ratio:.1%}" if ratio is not None else "Indisponível")
        )
        lines.append(
            f"Regra de nocaute aplicada: "
            f"{'SIM' if risk['nocaute_aplicado'] else 'NÃO'}"
        )

        lines.extend(["", "2. RESUMO EXECUTIVO"])
        lines.append(
            "Síntese elaborada a partir das avaliações e evidências "
            "listadas nas seções seguintes."
        )

        lines.extend(["", "3. AVALIAÇÃO DOS CRITÉRIOS"])
        for item in criteria:
            lines.append(
                f"\n{item['criterio']}: {item['classificacao']}"
            )
            lines.append(f"Justificativa: {item['justificativa']}")

            if item["evidencias"]:
                lines.append("Evidências:")
                for ev in item["evidencias"]:
                    if isinstance(ev, dict):
                        desc = ev.get("descricao", "Descrição não informada")
                        doc = ev.get("documento")
                        page = ev.get("pagina")
                        origin = []
                        if doc:
                            origin.append(f"documento: {doc}")
                        if page is not None:
                            origin.append(f"página: {page}")
                        suffix = f" ({'; '.join(origin)})" if origin else ""
                        lines.append(f"- {desc}{suffix}")
            else:
                lines.append("Evidências: nenhuma informada.")

        lines.extend(["", "4. ANÁLISE QUANTITATIVA E CONTEXTUAL"])
        lines.append(
            "Consulte as classificações e justificativas individuais acima. "
            "Não foram calculados indicadores adicionais fora das evidências."
        )

        lines.extend(["", "5. PRINCIPAIS GATILHOS DE RISCO"])
        negative_items = [
            item for item in criteria
            if item["classificacao"] == "NEGATIVO"
        ]
        if negative_items:
            for item in negative_items:
                lines.append(f"- {item['criterio']}: {item['justificativa']}")
        else:
            lines.append(
                "Nenhum critério foi classificado como NEGATIVO. "
                "Isso não significa ausência de risco."
            )

        lines.extend(["", "6. REGRA DE NOCAUTE"])
        if risk["eventos_nocaute_confirmados"]:
            for event in risk["eventos_nocaute_confirmados"]:
                lines.append(f"- Evento: {event.get('tipo', 'Não especificado')}")
                for ev in event.get("evidencias", []):
                    if isinstance(ev, dict):
                        lines.append(
                            f"  Evidência: {ev.get('descricao', 'Não informada')}"
                        )
        else:
            lines.append(
                "Nenhum evento de nocaute foi marcado como confirmado "
                "com evidências estruturadas."
            )

        lines.extend(["", "7. LIMITAÇÕES"])
        limitations = source_data.get("limitacoes", [])
        if isinstance(limitations, list) and limitations:
            lines.extend(f"- {str(value)}" for value in limitations)
        else:
            lines.append(
                "Não foram informadas limitações adicionais na saída "
                "estruturada do modelo. Isso não comprova que elas inexistam."
            )

        lines.extend([
            "",
            "8. CONCLUSÃO",
            "A classificação foi calculada conforme as regras experimentais "
            "implementadas. Sua interpretação deve considerar a cobertura "
            "dos critérios, as evidências disponíveis e as limitações acima.",
        ])

        return "\n".join(lines)
