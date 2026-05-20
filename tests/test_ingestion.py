import pytest
from pathlib import Path
from core.ingestion import DataIngestion

@pytest.fixture
def mock_config(tmp_path):
    """Gera uma configuração apontando para um diretório temporário real."""
    return {
        "data": {
            "reports_dir": str(tmp_path / "relatorios"),
            "target_keywords": ["EBITDA", "lucro líquido", "recuperação judicial"]
        }
    }

def test_filtrar_paragrafos_importantes(mock_config):
    ingestao = DataIngestion(mock_config)
    texto_teste = "O nosso EBITDA cresceu de forma sustentável.\nEsta linha fala sobre futebol.\nA empresa entrou em recuperação judicial ontem."
    
    resultado = ingestao.filtrar_paragrafos_importantes(texto_teste)
    
    assert "EBITDA" in resultado
    assert "recuperação judicial" in resultado
    assert "futebol" not in resultado

def test_process_reports_com_diretorio_real(mock_config):
    # Configura as pastas simuladas dentro do diretório temporário do sistema
    base_dir = Path(mock_config["data"]["reports_dir"])
    empresa_dir = base_dir / "americanas"
    empresa_dir.mkdir(parents=True, exist_ok=True)
    
    # Cria um arquivo de texto fingindo ser um relatório financeiro
    relatorio_file = empresa_dir / "release.txt"
    relatorio_file.write_text("Destaques: O lucro líquido caiu 50%.", encoding="utf-8")
    
    # Instancia a classe e processa
    ingestao = DataIngestion(mock_config)
    dados = ingestao.process_reports()
    
    # Validações
    assert len(dados) == 1
    assert dados[0]["empresa"] == "americanas"
    assert dados[0]["documento"] == "release.txt"
    assert "lucro líquido" in dados[0]["texto_extraido_filtrado"]