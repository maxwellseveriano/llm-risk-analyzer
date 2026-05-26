import yaml
from pathlib import Path
from tqdm import tqdm  # <-- Importação da barra de progresso

from core.ingestion import DataIngestion
from core.llm_factory import LLMFactory
from agents.risk_analyzer import RiskAnalyzerAgent
from agents.report_writer import ReportWriterAgent

def carregar_config():
    with open("config/config.yml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def main():
    print("Iniciando Pipeline de Análise de Risco (TCC)...\n")
    config = carregar_config()
    
    # ==========================================
    # MÓDULO 1: Ingestão
    # ==========================================
    print("[1/4] Lendo relatórios e extraindo palavras-chave...")
    ingestao = DataIngestion(config)
    dados_brutos = ingestao.process_reports()
    
    if not dados_brutos:
        print("❌ Nenhum dado para analisar. Encerrando.")
        return
        
    print(f" ✓ {len(dados_brutos)} documentos processados.\n")

    # ==========================================
    # MÓDULO 2: LLM Factory
    # ==========================================
    print("[2/4] Conectando ao modelo de Inteligência Artificial...")
    llm_client = LLMFactory.get_client(config)
    print(" ✓ LLM inicializado com sucesso.\n")
    
    # ==========================================
    # MÓDULO 3: Agente 1 (Analista)
    # ==========================================
    print("[3/4] Agente 1: Iniciando análise de risco técnica...")
    analista = RiskAnalyzerAgent(llm_client)
    analises_individuais = []
    
    # Criamos a barra de progresso para o Agente 1
    barra_agente_1 = tqdm(dados_brutos, unit="doc", bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]")
    
    for item in barra_agente_1:
        empresa = item["empresa"].upper()
        doc = item["documento"]
        
        # Atualiza o texto dinâmico ao lado da barra para mostrar o que está lendo
        barra_agente_1.set_description(f"Lendo: {empresa[:10]} ({doc[:15]})")
        
        # Chama a IA diretamente usando o método analyze (documento por documento)
        analise = analista.analyze(
            company_name=item["empresa"],
            document_name=item["documento"],
            extracted_text=item["texto_extraido_filtrado"]
        )
        
        analises_individuais.append({
            "empresa": item["empresa"],
            "documento": item["documento"],
            "analise_risco": analise
        })

    # ==========================================
    # CORREÇÃO E MÓDULO 4: Agente 2 (Redator)
    # ==========================================
    # Agrupamento das análises do Agente 1 por empresa
    analises_por_empresa = {}
    for res in analises_individuais:
        empresa = res["empresa"]
        if empresa not in analises_por_empresa:
            analises_por_empresa[empresa] = []
        analises_por_empresa[empresa].append(res)

    output_dir = Path(config.get("system", {}).get("output_dir", "saidas/"))
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n[4/4] Agente 2: Consolidando Pareceres Executivos...")
    redator = ReportWriterAgent(llm_client)

    # Criamos a barra de progresso para o Agente 2
    empresas_unicas = list(analises_por_empresa.items())
    barra_agente_2 = tqdm(empresas_unicas, unit="empresa", bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]")

    for empresa, analises_da_empresa in barra_agente_2:
        # Atualiza o texto dinâmico da barra 2
        barra_agente_2.set_description(f"Escrevendo: {empresa.upper()[:15]}")
        
        parecer_final_isolado = redator.generate_executive_summary(analises_da_empresa)
        
        nome_arquivo = f"analise_{empresa.lower().replace(' ', '_')}.log"
        caminho_arquivo = output_dir / nome_arquivo
        
        with open(caminho_arquivo, "w", encoding="utf-8") as f:
            f.write(f"=== RELATÓRIO DE RISCO DE CRÉDITO: {empresa.upper()} ===\n")
            f.write("="*60 + "\n\n")
            
            f.write("--- PARTE 1: NOTAS TÉCNICAS DO ANALISTA (AGENTE 1) ---\n")
            for item in analises_da_empresa:
                f.write(f"\n📄 Documento Base: {item['documento']}\n")
                f.write(f"{item['analise_risco']}\n")
                f.write("-" * 40 + "\n")
                
            f.write("\n\n--- PARTE 2: PARECER EXECUTIVO (AGENTE 2) ---\n\n")
            f.write(parecer_final_isolado)
            f.write("\n\n" + "="*60 + "\n")

    print(f"\n✅ PROCESSAMENTO CONCLUÍDO! Logs salvos na pasta '{output_dir}'.")

if __name__ == "__main__":
    main()