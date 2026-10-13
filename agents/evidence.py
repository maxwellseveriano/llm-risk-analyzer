"""Utilitários de evidências estruturadas: parse do JSON do agente 1,
verificação do suporte contra o texto da página e renderização textual
compatível com o agente 2."""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

CRITERIOS = [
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

_AUSENCIA = re.compile(
    r"^\s*(n[ãa]o h[áa]|n[ãa]o foram?|n[ãa]o (existem|existe|consta|constam|"
    r"mencion|apresent|informad)|nenhum[ao]?\b|sem (dados|informa))",
    re.IGNORECASE,
)


def _norm_alnum(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^0-9a-z]+", "", text.lower())


def _norm_criterio(name: Any) -> Optional[str]:
    key = _norm_alnum(name)
    for criterio in CRITERIOS:
        if _norm_alnum(criterio) == key:
            return criterio
    return None


def suporte_na_pagina(suporte: str, texto_pagina: str) -> bool:
    """True se todos os fragmentos do suporte (separados por '...') aparecem
    na página, ignorando acentos, caixa, espaços e pontuação."""
    pagina = _norm_alnum(texto_pagina)
    fragmentos = [f for f in re.split(r"\.{2,}|…", suporte or "") if _norm_alnum(f)]
    fragmentos = [_norm_alnum(f) for f in fragmentos]
    fragmentos = [f for f in fragmentos if len(f) >= 6]
    if not fragmentos:
        return False
    return all(f in pagina for f in fragmentos)


def extrair_json(resposta: str) -> Any:
    texto = (resposta or "").strip()
    texto = re.sub(r"^```(?:json)?\s*", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\s*```$", "", texto)
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        ini, fim = texto.find("{"), texto.rfind("}")
        if ini < 0 or fim <= ini:
            raise ValueError("Resposta sem objeto JSON.")
        return json.loads(texto[ini : fim + 1])


def interpretar_pagina(
    resposta: str, texto_pagina: str
) -> Tuple[List[Dict[str, Any]], int, Optional[str]]:
    """Converte a resposta do agente 1 em evidências válidas.

    Retorna (evidencias, itens_descartados, erro_parse). Itens sem critério
    válido, sem informação, sem suporte ou que sejam declarações de ausência
    ("Não há dados...") são descartados e contados.
    """
    try:
        payload = extrair_json(resposta)
    except (ValueError, json.JSONDecodeError) as exc:
        return [], 0, f"{type(exc).__name__}: {exc}"

    if isinstance(payload, dict):
        itens = payload.get("evidencias", [])
    else:
        itens = payload
    if not isinstance(itens, list):
        return [], 0, "Campo 'evidencias' ausente ou não é lista."

    validas: List[Dict[str, Any]] = []
    descartados = 0
    for item in itens:
        if not isinstance(item, dict):
            descartados += 1
            continue
        criterio = _norm_criterio(item.get("criterio"))
        informacao = str(item.get("informacao") or "").strip()
        suporte = str(item.get("suporte") or "").strip().strip('"“”').strip()
        if (
            criterio is None
            or not informacao
            or _AUSENCIA.match(informacao)
            or _norm_alnum(suporte) in ("", "vazio")
        ):
            descartados += 1
            continue
        validas.append(
            {
                "criterio": criterio,
                "informacao": informacao,
                "periodo": str(item.get("periodo") or "").strip() or None,
                "contexto": str(item.get("contexto") or "").strip(),
                "suporte": suporte,
                "suporte_verificado": suporte_na_pagina(suporte, texto_pagina),
            }
        )
    return validas, descartados, None


def renderizar_evidencias(evidencias: List[Dict[str, Any]]) -> str:
    """Texto entregue ao agente 2 (mesmo formato por página usado antes,
    agora só com evidências reais e com o código de cada evidência)."""
    por_pagina: Dict[int, List[Dict[str, Any]]] = {}
    for ev in evidencias:
        por_pagina.setdefault(ev["numero_pagina"], []).append(ev)

    blocos = []
    for pagina in sorted(por_pagina):
        linhas = [f"--- Página {pagina} ---"]
        por_criterio: Dict[str, List[Dict[str, Any]]] = {}
        for ev in por_pagina[pagina]:
            por_criterio.setdefault(ev["criterio"], []).append(ev)
        for criterio in CRITERIOS:
            for ev in por_criterio.get(criterio, []):
                if criterio not in [l[:-1] for l in linhas if l.endswith(":")]:
                    linhas.append(f"{criterio}:")
                periodo = f" (período: {ev['periodo']})" if ev.get("periodo") else ""
                linhas.append(f"- [{ev['codigo']}] Informação: {ev['informacao']}{periodo}")
                if ev.get("contexto"):
                    linhas.append(f"- Contexto: {ev['contexto']}")
                marca = "" if ev.get("suporte_verificado") else " [trecho não localizado na página]"
                linhas.append(f"- Suporte: \"{ev['suporte']}\"{marca}")
        blocos.append("\n".join(linhas))
    return "\n\n".join(blocos)
