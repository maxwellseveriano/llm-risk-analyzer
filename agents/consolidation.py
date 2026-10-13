"""Consolidação de evidências antes do agente 2.

Agrupa por critério e período, remove duplicatas (mantendo TODAS as fontes
documento/página) e gera uma visão ordenada cronologicamente, com um quadro
de cobertura por documento. Não usa LLM: é determinística e auditável.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agents.evidence import CRITERIOS, _norm_alnum

_NUM = re.compile(r"\d+(?:[.,]\d+)*")
_PALAVRA = re.compile(r"[a-zà-ú]{3,}")

LIMIAR_SIMILARIDADE = 0.5


def chave_periodo(texto: Optional[str]) -> Tuple[int, int]:
    """(ano, trimestre) a partir de '3T22', '2022_3T', '2021_T4', '4T21',
    '2022'. Desconhecido → (9999, 9). Trimestre 0 = ano inteiro."""
    t = (texto or "").upper().replace(".PDF", "")
    m = re.search(r"([1-4])\s*T\s*(\d{2,4})", t) or re.search(
        r"(\d{4})[\s_-]*([1-4])\s*T", t
    )
    if m:
        a, b = m.group(1), m.group(2)
        if len(a) == 4:  # formato 2022_3T
            return int(a), int(b)
        ano = int(b)
        return (2000 + ano if ano < 100 else ano), int(a)
    m = re.search(r"(\d{4})[\s_-]*T\s*([1-4])", t)  # 2021_T4
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"\b(20\d{2})\b", t)
    if m:
        return int(m.group(1)), 0
    return 9999, 9


def _numeros(texto: str) -> frozenset:
    return frozenset(n.replace(".", "").replace(",", ".") for n in _NUM.findall(texto))


def _palavras(texto: str) -> frozenset:
    return frozenset(_PALAVRA.findall(texto.lower()))


def _jaccard(a: frozenset, b: frozenset) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _mesma_evidencia(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    if _norm_alnum(a["informacao"]) == _norm_alnum(b["informacao"]):
        return True
    na, nb = _numeros(a["informacao"]), _numeros(b["informacao"])
    if not na or na != nb:
        return False
    # mesmos números só valem como duplicata se o período declarado for o
    # mesmo e a descrição for parecida (evita fundir métricas diferentes
    # que por acaso têm o mesmo valor).
    if _norm_alnum(a.get("periodo") or "") != _norm_alnum(b.get("periodo") or ""):
        return False
    return _jaccard(_palavras(a["informacao"]), _palavras(b["informacao"])) >= LIMIAR_SIMILARIDADE


def consolidar(evidencias: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Cada evidência de entrada: criterio, informacao, periodo, contexto,
    suporte, suporte_verificado, codigo, documento, numero_pagina.

    Saída: itens consolidados com `fontes` (lista de codigo/documento/pagina),
    `repeticoes` (quantas evidências foram fundidas) e `suporte_verificado`
    (verdadeiro se alguma fonte foi verificada)."""
    itens: List[Dict[str, Any]] = []
    for ev in evidencias:
        fonte = {
            "codigo": ev["codigo"],
            "documento": ev["documento"],
            "pagina": ev["numero_pagina"],
        }
        alvo = next(
            (
                it
                for it in itens
                if it["criterio"] == ev["criterio"] and _mesma_evidencia(it, ev)
            ),
            None,
        )
        if alvo is None:
            itens.append(
                {
                    "criterio": ev["criterio"],
                    "informacao": ev["informacao"],
                    "periodo": ev.get("periodo"),
                    "contexto": ev.get("contexto") or "",
                    "suporte": ev.get("suporte") or "",
                    "suporte_verificado": bool(ev.get("suporte_verificado")),
                    "fontes": [fonte],
                    "repeticoes": 1,
                }
            )
            continue
        alvo["repeticoes"] += 1
        if fonte not in alvo["fontes"]:
            alvo["fontes"].append(fonte)
        # prefere a versão com suporte verificado (e depois a mais completa)
        if (ev.get("suporte_verificado") and not alvo["suporte_verificado"]) or (
            bool(ev.get("suporte_verificado")) == alvo["suporte_verificado"]
            and len(ev.get("contexto") or "") > len(alvo["contexto"])
        ):
            alvo.update(
                contexto=ev.get("contexto") or "",
                suporte=ev.get("suporte") or "",
                suporte_verificado=bool(ev.get("suporte_verificado")),
            )
    return itens


def _chave_item(item: Dict[str, Any]) -> Tuple[Tuple[int, int], Tuple[int, int], int]:
    por_periodo = chave_periodo(item.get("periodo"))
    por_doc = min(
        (chave_periodo(f["documento"]) for f in item["fontes"]),
        default=(9999, 9),
    )
    return (por_periodo, por_doc, item["fontes"][0]["pagina"])


def renderizar(
    itens: Sequence[Dict[str, Any]], documentos: Sequence[str]
) -> str:
    """Texto entregue ao agente 2: quadro de cobertura + evidências por
    critério, ordenadas por período (mais antigo primeiro)."""
    docs = sorted(set(documentos), key=lambda d: (chave_periodo(d), d))
    linhas = ["QUADRO DE COBERTURA (nº de evidências distintas por documento e critério)"]
    for crit in CRITERIOS:
        por_doc = []
        for d in docs:
            n = sum(
                1
                for it in itens
                if it["criterio"] == crit
                and any(f["documento"] == d for f in it["fontes"])
            )
            por_doc.append(f"{d}={n}")
        linhas.append(f"- {crit}: " + ", ".join(por_doc))
    linhas.append("")
    linhas.append(
        "Evidências organizadas por critério e ordenadas por período. "
        "Cada evidência lista todas as fontes (documento, página) em que foi "
        "encontrada; cite o documento e a página de uma dessas fontes."
    )

    for crit in CRITERIOS:
        do_crit = sorted(
            (it for it in itens if it["criterio"] == crit), key=_chave_item
        )
        linhas.append("")
        linhas.append(f"## {crit}")
        if not do_crit:
            linhas.append("(nenhuma evidência extraída para este critério)")
            continue
        for it in do_crit:
            periodo = f" (período: {it['periodo']})" if it.get("periodo") else ""
            codigos = ",".join(f["codigo"] for f in it["fontes"])
            fontes = "; ".join(f"{f['documento']}, p. {f['pagina']}" for f in it["fontes"])
            linhas.append(f"- [{codigos}] {it['informacao']}{periodo}")
            if it["contexto"]:
                linhas.append(f"  Contexto: {it['contexto']}")
            marca = "" if it["suporte_verificado"] else " [trecho não localizado na página]"
            linhas.append(f"  Suporte: \"{it['suporte']}\"{marca}")
            linhas.append(f"  Fontes: {fontes}")
    return "\n".join(linhas)
