import json
from pathlib import Path
from typing import List, Dict
import pypdf

class DataIngestion:
    def __init__(self, config: Dict):
        self.config = config
        # Busca as configurações com fallbacks seguros para evitar TypeErrors
        data_config = config.get("data", {})
        self.reports_path = Path(data_config.get("reports_dir", "relatorios"))
        self.keywords = data_config.get("target_keywords", [])

    def extrair_texto_pdf(self, caminho_pdf: Path) -> str:
        """Extrai o texto bruto de um arquivo PDF."""
        texto_completo = ""
        try:
            with open(caminho_pdf, "rb") as f:
                leitor = pypdf.PdfReader(f)
                for pagina in leitor.pages:
                    texto = pagina.extract_text()
                    if texto:
                        texto_completo += texto + "\n"
        except Exception as e:
            print(f"Erro ao ler o PDF {caminho_pdf}: {e}")
        return texto_completo

    def filtrar_paragrafos_importantes(self, texto_bruto: str) -> str:
        """Filtra apenas as linhas/parágrafos que contêm as palavras-chave."""
        if not texto_bruto:
            return ""
        
        linhas = texto_bruto.split("\n")
        linhas_relevantes = []
        
        for linha in linhas:
            # Verifica se alguma palavra-chave está presente na linha (case-insensitive)
            if any(kw.lower() in linha.lower() for kw in self.keywords):
                linhas_relevantes.append(linha.strip())
                
        return "\n".join(linhas_relevantes)

    def process_reports(self) -> List[Dict]:
        """Varre a pasta de relatórios e processa os documentos por empresa."""
        structured_data = []
        
        if not self.reports_path.exists():
            return structured_data

        # Percorre as subpastas (cada uma representa uma empresa)
        for company_folder in self.reports_path.iterdir():
            if company_folder.is_dir():
                nome_empresa = company_folder.name
                
                # Procura por arquivos PDF ou TXT dentro da pasta da empresa
                for arquivo in company_folder.iterdir():
                    if arquivo.is_file() and arquivo.suffix.lower() in [".pdf", ".txt"]:
                        
                        # Extração de texto dependendo do formato
                        if arquivo.suffix.lower() == ".pdf":
                            texto_bruto = self.extrair_texto_pdf(arquivo)
                        else:
                            texto_bruto = arquivo.read_text(encoding="utf-8", errors="ignore")
                        
                        texto_filtrado = self.filtrar_paragrafos_importantes(texto_bruto)
                        
                        # Armazena o resultado estruturado
                        structured_data.append({
                            "empresa": nome_empresa,
                            "documento": arquivo.name,
                            "texto_extraido_filtrado": texto_filtrado
                        })
                        
        return structured_data