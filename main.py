import argparse
import datetime
import json
from pathlib import Path
from tqdm import tqdm

from core.config import carregar_config
from core.ingestion import DataIngestion
from core.llm_factory import LLMFactory
from agents.risk_analyzer import RiskAnalyzerAgent
from agents.report_writer import ReportWriterAgent
from agents.consolidation import (
    chave_periodo,
    consolidar,
    renderizar as renderizar_consolidado,
)

# Importando a estrutura do nosso banco SQLite
from database.models import get_engine, init_db, get_session
from database.models import (
    AnaliseAgente1,
    ChamadaAgente2,
    Documento,
    Empresa,
    EvidenciaAgente1,
    Execucao,
    PaginaAgente1,
    ParecerFinal,
)

def run_step_1(config, llm_client, session, execucao):
    """MÓDULO 1: Extração e Resumo (Gravando no SQLite)"""
    print("\n" + "="*40)
    print("🚀 INICIANDO STEP 1: EXTRAÇÃO E RESUMO")
    print("="*40)
    
    ingestao = DataIngestion(config)
    dados_brutos = ingestao.process_reports()
    
    if not dados_brutos:
        print("❌ Nenhum dado PDF encontrado.")
        return

    analista = RiskAnalyzerAgent(llm_client)
    
    for item in dados_brutos:
        empresa_nome = item["empresa"].upper()
        doc_nome = item["documento"]
        
        # 1. Busca ou Cadastra a Empresa no Banco
        empresa_db = session.query(Empresa).filter_by(nome=empresa_nome).first()
        if not empresa_db:
            empresa_db = Empresa(nome=empresa_nome)
            session.add(empresa_db)
            session.commit() # Confirma para gerar o ID
            
        # 2. Busca ou Cadastra o Documento no Banco
        doc_db = session.query(Documento).filter_by(nome_arquivo=doc_nome, id_empresa=empresa_db.id_empresa).first()
        if not doc_db:
            doc_db = Documento(nome_arquivo=doc_nome, id_empresa=empresa_db.id_empresa)
            session.add(doc_db)
            session.commit()
            
        print(f"Lendo e resumindo: {empresa_nome} - {doc_nome}...")
        resultado = analista.analyze_document(
            company_name=item["empresa"],
            document_name=item["documento"],
            pages=item["paginas"],
            codigo_prefixo=f"D{doc_db.id_documento}-",
        )

        # 4. Grava o resumo no banco de dados!
        nova_analise = AnaliseAgente1(
            id_documento=doc_db.id_documento,
            id_execucao=execucao.id_execucao,
            texto_resumo=resultado["texto_resumo"],
        )
        session.add(nova_analise)
        session.flush()  # gera id_analise

        # 5. Log por página (inclui VAZIO) e evidências estruturadas
        for pag in resultado["paginas"]:
            pagina_db = PaginaAgente1(
                id_analise=nova_analise.id_analise,
                id_documento=doc_db.id_documento,
                id_execucao=execucao.id_execucao,
                numero_pagina=pag["numero_pagina"],
                texto_pagina=pag["texto_pagina"],
                resposta_bruta=pag["resposta_bruta"],
                vazio=pag["vazio"],
                erro_parse=pag["erro_parse"],
                itens_descartados=pag["itens_descartados"],
            )
            session.add(pagina_db)
            session.flush()
            for ev in pag["evidencias"]:
                session.add(
                    EvidenciaAgente1(
                        codigo=ev["codigo"],
                        id_pagina=pagina_db.id_pagina,
                        id_analise=nova_analise.id_analise,
                        id_documento=doc_db.id_documento,
                        numero_pagina=ev["numero_pagina"],
                        criterio=ev["criterio"],
                        informacao=ev["informacao"],
                        periodo=ev["periodo"],
                        contexto=ev["contexto"],
                        suporte=ev["suporte"],
                        suporte_verificado=1 if ev["suporte_verificado"] else 0,
                    )
                )
        session.commit()

    print("\n✅ STEP 1 CONCLUÍDO! Todos os resumos estão salvos no SQLite.")


def montar_entrada_agente2(session, empresa_nome, resumos_db):
    """Monta a lista de análises que o Agente 2 recebe.

    - Análises com evidências estruturadas (páginas registradas) são
      consolidadas em UM item único, ordenado por critério e período.
    - Análises antigas (sem registro de páginas) entram como texto bruto.
    """
    evidencias, documentos, legados = [], [], []
    bruto = 0
    for r in resumos_db:
        nome_doc = r.documento.nome_arquivo
        tem_paginas = (
            session.query(PaginaAgente1.id_pagina)
            .filter(PaginaAgente1.id_analise == r.id_analise)
            .first()
            is not None
        )
        if not tem_paginas:
            legados.append(
                {
                    "empresa": empresa_nome,
                    "documento": nome_doc,
                    "analise_risco": r.texto_resumo,
                }
            )
            continue
        documentos.append(nome_doc)
        for ev in (
            session.query(EvidenciaAgente1)
            .filter(EvidenciaAgente1.id_analise == r.id_analise)
            .order_by(EvidenciaAgente1.numero_pagina, EvidenciaAgente1.id_evidencia)
            .all()
        ):
            bruto += 1
            evidencias.append(
                {
                    "codigo": ev.codigo,
                    "documento": nome_doc,
                    "numero_pagina": ev.numero_pagina,
                    "criterio": ev.criterio,
                    "informacao": ev.informacao,
                    "periodo": ev.periodo,
                    "contexto": ev.contexto,
                    "suporte": ev.suporte,
                    "suporte_verificado": bool(ev.suporte_verificado),
                }
            )

    entrada = []
    if documentos:
        itens = consolidar(evidencias)
        print(
            f"   Consolidação {empresa_nome}: {bruto} evidências -> "
            f"{len(itens)} distintas ({bruto - len(itens)} duplicatas fundidas)"
        )
        docs_ordenados = sorted(set(documentos), key=lambda d: (chave_periodo(d), d))
        entrada.append(
            {
                "empresa": empresa_nome,
                "documento": ", ".join(docs_ordenados),
                "analise_risco": renderizar_consolidado(itens, docs_ordenados)
                if itens
                else "Nenhuma evidência financeira ou contextual relevante "
                "foi extraída destes documentos.",
            }
        )
    return entrada + legados


def run_step_2(config, llm_client, session, execucao, id_execucao_analises):
    """MÓDULO 2: Julgamento (Lendo do SQLite)"""
    print("\n" + "="*40)
    print("⚖️ INICIANDO STEP 2: PARECER DO CRO")
    print("="*40)

    # Busca todas as empresas cadastradas
    empresas = session.query(Empresa).all()
    if not empresas:
        print("❌ Nenhuma empresa encontrada no banco.")
        return

    redator = ReportWriterAgent(llm_client)

    for empresa in empresas:
        # Busca no banco TODOS os resumos atrelados aos documentos dessa empresa (O superpoder do SQL!)
        resumos_db = (
            session.query(AnaliseAgente1)
            .join(Documento)
            .filter(
                Documento.id_empresa == empresa.id_empresa,
                AnaliseAgente1.id_execucao == id_execucao_analises,
            )
            .order_by(AnaliseAgente1.data_processamento.desc())
            .all()
        )
        resumos_por_documento = {}
        for resumo in resumos_db:
            resumos_por_documento.setdefault(resumo.id_documento, resumo)
        resumos_db = list(resumos_por_documento.values())
        
        if not resumos_db:
            continue
            
        print(f"Julgando: {empresa.nome}...")
        
        # Consolida evidências estruturadas (agrupa por critério/período,
        # remove duplicatas e preserva todas as fontes) e monta a entrada
        # do Agente 2. Análises antigas seguem pelo texto bruto.
        analises_da_empresa = montar_entrada_agente2(
            session, empresa.nome, resumos_db
        )
            
        # O Agente 2 gera o texto final
        parecer_texto = redator.generate_executive_summary(analises_da_empresa)

        resultado = redator.last_result or {}
        estruturado = resultado.get("resultado_estruturado")
        if resultado.get("erro"):
            status_validacao = "erro"
        elif estruturado is None:
            status_validacao = None
        elif estruturado.get("pontuacao") is None:
            status_validacao = "inconclusivo"
        else:
            status_validacao = "ok"

        # Salva o Relatório no Banco de Dados
        novo_parecer = ParecerFinal(
            id_empresa=empresa.id_empresa,
            id_execucao=execucao.id_execucao,
            texto_parecer=parecer_texto,
            analises=resumos_db,
            pontuacao=estruturado.get("pontuacao") if estruturado else None,
            resultado_json=(
                json.dumps(estruturado, ensure_ascii=False, default=str)
                if estruturado
                else None
            ),
            status_validacao=status_validacao,
        )
        session.add(novo_parecer)
        session.flush()  # gera id_parecer

        # Input e output brutos do agente 2
        chamada = redator.last_call
        if chamada:
            session.add(
                ChamadaAgente2(
                    id_parecer=novo_parecer.id_parecer,
                    id_empresa=empresa.id_empresa,
                    id_execucao=execucao.id_execucao,
                    system_prompt=chamada["system_prompt"],
                    prompt=chamada["prompt"],
                    resposta_bruta=chamada["resposta_bruta"],
                    chars_prompt=chamada["chars_prompt"],
                    erro=chamada["erro"],
                )
            )
        session.commit()
        
        # BÔNUS: Continua exportando o arquivo .log para você ler facilmente na pasta
        output_dir = Path(config.get("system", {}).get("final_reports_dir", "saidas/pareceres_finais/"))
        output_dir.mkdir(parents=True, exist_ok=True)
        caminho_arquivo = output_dir / f"rating_{empresa.nome.lower().replace(' ', '_')}.log"
        with open(caminho_arquivo, "w", encoding="utf-8") as f:
            f.write(f"=== RELATÓRIO DO BANCO DE DADOS: {empresa.nome} ===\n\n{parecer_texto}")

    print("\n✅ STEP 2 CONCLUÍDO! Relatórios salvos no banco e na pasta.")


def main():
    parser = argparse.ArgumentParser(description="Pipeline com SQLite")
    parser.add_argument("--step", choices=["1", "2", "all"], default="all")
    args = parser.parse_args()

    config = carregar_config()
    llm_client = LLMFactory.get_client(config)
    
    # 🔌 LIGA O BANCO DE DADOS AQUI (Injeta nas funções)
    engine = get_engine(config)
    init_db(engine) # Cria o risk_analysis.db na hora se não existir
    session = get_session(engine)
    execucao = Execucao(
        etapa_solicitada=args.step,
        provedor_llm=config.get("llm", {}).get("active_provider"),
        modelo_llm=config.get("llm", {})
        .get(config.get("llm", {}).get("active_provider", "ollama"), {})
        .get("model_name"),
    )
    session.add(execucao)
    session.commit()

    try:
        if args.step in ["1", "all"]:
            run_step_1(config, llm_client, session, execucao)
            
        if args.step in ["2", "all"]:
            id_execucao_analises = execucao.id_execucao
            if args.step == "2":
                ultima_execucao_step_1 = (
                    session.query(Execucao)
                    .join(AnaliseAgente1)
                    .filter(Execucao.etapa_solicitada.in_(["1", "all"]))
                    .order_by(Execucao.data_inicio.desc())
                    .first()
                )
                if not ultima_execucao_step_1:
                    raise RuntimeError(
                        "Nenhuma análise do STEP 1 encontrada no banco."
                    )
                id_execucao_analises = ultima_execucao_step_1.id_execucao

            run_step_2(config, llm_client, session, execucao, id_execucao_analises)
        execucao.status = "concluida"
        execucao.data_fim = datetime.datetime.utcnow()
        session.commit()
    except Exception as error:
        execucao.status = "falhou"
        execucao.mensagem_erro = str(error)
        execucao.data_fim = datetime.datetime.utcnow()
        session.commit()
        raise
    finally:
        session.close() # Sempre fecha a conexão no final!

if __name__ == "__main__":
    main()