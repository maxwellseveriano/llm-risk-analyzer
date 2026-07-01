import argparse
import json
import yaml
from pathlib import Path
from tqdm import tqdm

from core.ingestion import DataIngestion
from core.llm_factory import LLMFactory
from agents.risk_analyzer import RiskAnalyzerAgent
from agents.report_writer import ReportWriterAgent

def carregar_config():
    with open("config/config.yml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def run_step_1(config, llm_client):
    """MÓDULO 1 e 3: Ingestão e Agente 1 (Resumo)"""
    print("\n" + "="*40)
    print("🚀 INICIANDO STEP 1: EXTRAÇÃO E RESUMO")
    print("="*40)
    
    ingestao = DataIngestion(config)
    dados_brutos = ingestao.process_reports()
    
    if not dados_brutos:
        print("❌ Nenhum dado PDF encontrado para analisar.")
        return
        
    print(f" ✓ {len(dados_brutos)} documentos carregados para leitura.\n")

    # MODIFICAÇÃO: Lendo o caminho diretamente do config.yml
    cache_dir = Path(config.get("system", {}).get("intermediates_dir", "saidas/intermediarios/"))
    cache_dir.mkdir(parents=True, exist_ok=True)

    analista = RiskAnalyzerAgent(llm_client)
    barra_agente_1 = tqdm(dados_brutos, unit="doc", bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]")
    
    for item in barra_agente_1:
        empresa = item["empresa"].upper()
        doc_nome = item["documento"]
        total_pags = len(item["paginas"])
        
        barra_agente_1.set_description(f"Lendo: {empresa[:10]} ({total_pags} págs)")
        
        analise_completa = analista.process_document(
            company_name=item["empresa"],
            document_name=item["documento"],
            pages=item["paginas"]
        )
        
        nome_arquivo = f"{empresa.lower()}_{doc_nome}.json"
        caminho_cache = cache_dir / nome_arquivo
        
        dados_salvos = {
            "empresa": item["empresa"],
            "documento": doc_nome,
            "analise_risco": analise_completa
        }
        
        with open(caminho_cache, "w", encoding="utf-8") as f:
            json.dump(dados_salvos, f, ensure_ascii=False, indent=4)

    print(f"\n✅ STEP 1 CONCLUÍDO! Resumos salvos em '{cache_dir}'.")


def run_step_2(config, llm_client):
    """MÓDULO 4: Agente 2 (Julgamento e Parecer Final)"""
    print("\n" + "="*40)
    print("⚖️ INICIANDO STEP 2: PARECER DO CRO")
    print("="*40)

    # MODIFICAÇÃO: Lendo o caminho do cache diretamente do config.yml
    cache_dir = Path(config.get("system", {}).get("intermediates_dir", "saidas/intermediarios/"))
    if not cache_dir.exists() or not list(cache_dir.glob("*.json")):
        print(f"❌ Nenhum resumo intermediário encontrado em '{cache_dir}'. Rode o STEP 1 primeiro.")
        return

    analises_por_empresa = {}
    arquivos_lidos = 0
    
    for arquivo in cache_dir.glob("*.json"):
        with open(arquivo, "r", encoding="utf-8") as f:
            dado = json.load(f)
            empresa = dado["empresa"]
            
            if empresa not in analises_por_empresa:
                analises_por_empresa[empresa] = []
            analises_por_empresa[empresa].append(dado)
            arquivos_lidos += 1
            
    print(f" ✓ {arquivos_lidos} resumos intermediários carregados do disco.\n")

    # MODIFICAÇÃO: Lendo o caminho de saída final diretamente do config.yml
    output_dir = Path(config.get("system", {}).get("final_reports_dir", "saidas/pareceres_finais/"))
    output_dir.mkdir(parents=True, exist_ok=True)

    redator = ReportWriterAgent(llm_client)
    empresas_unicas = list(analises_por_empresa.items())
    barra_agente_2 = tqdm(empresas_unicas, unit="empresa", bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]")

    for empresa, analises_da_empresa in barra_agente_2:
        barra_agente_2.set_description(f"Julgando: {empresa.upper()[:15]}")
        
        parecer_final = redator.generate_executive_summary(analises_da_empresa)
        
        nome_arquivo = f"rating_{empresa.lower().replace(' ', '_')}.log"
        caminho_arquivo = output_dir / nome_arquivo
        
        with open(caminho_arquivo, "w", encoding="utf-8") as f:
            f.write(f"=== RELATÓRIO DE RISCO DE CRÉDITO: {empresa.upper()} ===\n")
            f.write("="*60 + "\n\n")
            
            f.write("--- PARTE 1: INSUMOS EXTRAÍDOS (AGENTE 1) ---\n")
            for item in analises_da_empresa:
                f.write(f"\n📄 Documento Base: {item['documento']}\n")
                f.write(f"{item['analise_risco']}\n")
                f.write("-" * 40 + "\n")
                
            f.write("\n\n--- PARTE 2: PARECER EXECUTIVO (AGENTE 2) ---\n\n")
            f.write(parecer_final)
            f.write("\n\n" + "="*60 + "\n")

    print(f"\n✅ STEP 2 CONCLUÍDO! Pareceres finais salvos em '{output_dir}'.")


def main():
    parser = argparse.ArgumentParser(description="Pipeline de Risco de Crédito Multiagente")
    parser.add_argument(
        "--step", 
        choices=["1", "2", "all"], 
        default="all", 
        help="Executa uma etapa específica: '1' (Resumo), '2' (Parecer) ou 'all' (Tudo)"
    )
    args = parser.parse_args()

    config = carregar_config()
    llm_client = LLMFactory.get_client(config)

    if args.step in ["1", "all"]:
        run_step_1(config, llm_client)
        
    if args.step in ["2", "all"]:
        run_step_2(config, llm_client)

if __name__ == "__main__":
    main()