import yaml
from pathlib import Path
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
    
    # MÓDULO 1: Ingestão e Filtro
    print("[1/3] Lendo relatórios e extraindo palavras-chave...")
    ingestao = DataIngestion(config)
    dados_brutos = ingestao.process_reports()
    print(f" -> {len(dados_brutos)} documentos processados.\n")
    
    if not dados_brutos:
        print("Nenhum dado para analisar. Encerrando.")
        return

    # MÓDULO 2: Fábrica de IA
    print("[2/3] Conectando ao modelo de Inteligência Artificial...")
    llm_client = LLMFactory.get_client(config)
    print(" -> LLM inicializado com sucesso.\n")
    
    
    # MÓDULO 3: Agente 1 (Analista)
    print("[3/4] Agente 1: Iniciando análise de risco em lote...")
    analista = RiskAnalyzerAgent(llm_client)
    analises_individuais = analista.process_all(dados_brutos)
    
    for res in analises_individuais:
        print(f" ✓ Análise concluída para {res['empresa'].upper()}")

    # MÓDULO 4: Agente 2 (Redator Executivo)
    print("\n[4/4] Agente 2: Consolidando o Parecer Executivo...")
    redator = ReportWriterAgent(llm_client)
    parecer_final = redator.generate_executive_summary(analises_individuais)
    
    # Exibindo rápido no terminal
    print(" ✓ Parecer gerado com sucesso!")

    # ==========================================
    # NOVO MÓDULO: EXPORTAÇÃO E LOG DE RESULTADOS
    # ==========================================
    # Lê a pasta de saída do config.yml (usa "saidas/" como padrão se não achar)
    output_dir = Path(config.get("system", {}).get("output_dir", "saidas/"))
    output_dir.mkdir(parents=True, exist_ok=True) # Cria a pasta se ela não existir
    
    print(f"\n[Extra] Salvando arquivos de log na pasta '{output_dir}'...")

    # 1. Agrupar as análises do Agente 1 por empresa
    analises_por_empresa = {}
    for res in analises_individuais:
        empresa = res["empresa"]
        if empresa not in analises_por_empresa:
            analises_por_empresa[empresa] = []
        analises_por_empresa[empresa].append(res)

    # 2. Criar um arquivo para cada empresa
    for empresa, analises in analises_por_empresa.items():
        # Cria um nome de arquivo limpo (ex: analise_americanas.log)
        nome_arquivo = f"analise_{empresa.lower().replace(' ', '_')}.log"
        caminho_arquivo = output_dir / nome_arquivo
        
        with open(caminho_arquivo, "w", encoding="utf-8") as f:
            f.write(f"=== RELATÓRIO DE RISCO DE CRÉDITO: {empresa.upper()} ===\n")
            f.write("="*60 + "\n\n")
            
            # Grava as análises isoladas do Agente 1
            f.write("--- PARTE 1: NOTAS TÉCNICAS DO ANALISTA (AGENTE 1) ---\n")
            for item in analises:
                f.write(f"\n📄 Documento Base: {item['documento']}\n")
                f.write(f"{item['analise_risco']}\n")
                f.write("-" * 40 + "\n")
                
            # Grava o parecer final do Agente 2
            f.write("\n\n--- PARTE 2: PARECER EXECUTIVO (AGENTE 2) ---\n\n")
            f.write(parecer_final)
            f.write("\n\n" + "="*60 + "\n")
            
        print(f" 💾 Salvo: {caminho_arquivo}")

    print("\n✅ PROCESSAMENTO CONCLUÍDO COM SUCESSO!")

if __name__ == "__main__":
    main()