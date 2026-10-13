import json
from unittest.mock import patch

from sqlalchemy import create_engine

import main
from database.models import (
    ChamadaAgente2,
    EvidenciaAgente1,
    Execucao,
    PaginaAgente1,
    ParecerFinal,
    get_session,
    init_db,
)
from agents.report_writer import CRITERIOS

TEXTO = "O lucro líquido foi de R$ 20,2 milhões no 3T22."


class FakeLLM:
    """Responde ao agente 1 (por página) e ao agente 2 (JSON de critérios)."""

    def predict(self, prompt, system_prompt=None):
        if "ReportWriterAgent" in (system_prompt or ""):
            return json.dumps({
                "criterios": [
                    {"criterio": c, "classificacao": "NÃO EVIDENCIADO",
                     "fato_observado": "", "interpretacao": "",
                     "justificativa": "x", "evidencias": []}
                    for c in CRITERIOS
                ],
                "eventos_nocaute": [], "limitacoes": [],
            })
        if "Página: 1" in prompt:
            return json.dumps({"evidencias": [{
                "criterio": "Rentabilidade",
                "informacao": "Lucro líquido de R$ 20,2 milhões no 3T22.",
                "periodo": "3T22", "contexto": "Resultado do trimestre.",
                "suporte": "lucro líquido foi de R$ 20,2 milhões"}]})
        return json.dumps({"evidencias": []})


def test_fluxo_completo_grava_logs_e_nao_quebra(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    engine = create_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(engine)
    session = get_session(engine)
    execucao = Execucao(etapa_solicitada="all")
    session.add(execucao)
    session.commit()

    dados = [{"empresa": "weg", "documento": "2025_1T.pdf", "paginas": [
        {"numero_pagina": 1, "texto": TEXTO},
        {"numero_pagina": 2, "texto": "Capa."}]}]
    config = {"system": {"final_reports_dir": str(tmp_path / "out")}}

    with patch.object(main.DataIngestion, "process_reports", return_value=dados), \
         patch("agents.risk_analyzer.time.sleep"):
        main.run_step_1(config, FakeLLM(), session, execucao)
        main.run_step_2(config, FakeLLM(), session, execucao, execucao.id_execucao)

    paginas = session.query(PaginaAgente1).order_by(PaginaAgente1.numero_pagina).all()
    assert [p.vazio for p in paginas] == [0, 1]
    ev = session.query(EvidenciaAgente1).one()
    assert (ev.numero_pagina, ev.suporte_verificado) == (1, 1)
    parecer = session.query(ParecerFinal).one()
    assert parecer.status_validacao == "inconclusivo"
    assert parecer.resultado_json
    chamada = session.query(ChamadaAgente2).one()
    assert "[D1-E0001]" in chamada.prompt
    assert chamada.resposta_bruta and chamada.erro is None
    session.close()
