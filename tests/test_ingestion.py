import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
from core.ingestion import DataIngestion

@pytest.fixture
def config_mock():
    return {
        "data": {
            "reports_dir": "tests/fake_dir"
        }
    }

@patch("core.ingestion.pypdf.PdfReader")
def test_extrair_todas_paginas(mock_pdf_reader, config_mock):
    # Arrange: Criamos um PDF falso com 1 página boa e 1 página em branco
    ingestao = DataIngestion(config_mock)

    mock_page_1 = MagicMock()
    mock_page_1.extract_text.return_value = "Texto financeiro real da página 1."

    mock_page_2 = MagicMock()
    mock_page_2.extract_text.return_value = "   \n  " # Página vazia/em branco

    mock_pdf = MagicMock()
    mock_pdf.pages = [mock_page_1, mock_page_2]
    mock_pdf_reader.return_value = mock_pdf

    # Act
    with patch("builtins.open", MagicMock()):
        resultado = ingestao.extrair_todas_paginas(Path("fake.pdf"))

    # Assert: Só deve ter sobrado a página 1
    assert len(resultado) == 1
    assert resultado[0]["numero_pagina"] == 1
    assert "Texto financeiro real" in resultado[0]["texto"]

@patch("core.ingestion.Path.exists")
@patch("core.ingestion.Path.iterdir")
@patch.object(DataIngestion, 'extrair_todas_paginas')
def test_process_reports_com_sucesso(mock_extrair, mock_iterdir, mock_exists, config_mock):
    # Arrange: Simulamos a leitura dos diretórios do sistema
    mock_exists.return_value = True

    mock_dir_empresa = MagicMock()
    mock_dir_empresa.is_dir.return_value = True
    mock_dir_empresa.name = "WEG"

    mock_arquivo_pdf = MagicMock()
    mock_arquivo_pdf.name = "relatorio.pdf"

    mock_dir_empresa.glob.return_value = [mock_arquivo_pdf]
    mock_iterdir.return_value = [mock_dir_empresa]

    # Simulamos o retorno das páginas extraídas
    mock_extrair.return_value = [{"numero_pagina": 1, "texto": "Teste"}]

    ingestao = DataIngestion(config_mock)

    # Act
    resultado = ingestao.process_reports()

    # Assert: Validamos a estrutura exata do novo dicionário gerado
    assert len(resultado) == 1
    assert resultado[0]["empresa"] == "WEG"
    assert resultado[0]["documento"] == "relatorio.pdf"
    assert len(resultado[0]["paginas"]) == 1