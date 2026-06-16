import os
from pathlib import Path
import pypdf

class DataIngestion:
    def __init__(self, config: dict):
        self.reports_dir = Path(config.get("data", {}).get("reports_dir", "relatorios/"))

    def process_reports(self) -> list:
        dados_brutos = []
        if not self.reports_dir.exists():
            print(f"Diretório {self.reports_dir} não encontrado.")
            return dados_brutos

        for empresa_dir in self.reports_dir.iterdir():
            if empresa_dir.is_dir():
                empresa_nome = empresa_dir.name
                for arquivo in empresa_dir.glob("*.pdf"):
                    # Agora chamamos o extrator de todas as páginas
                    paginas = self.extrair_todas_paginas(arquivo)
                    if paginas:
                        dados_brutos.append({
                            "empresa": empresa_nome,
                            "documento": arquivo.name,
                            "paginas": paginas # <-- Agora passamos a lista de páginas!
                        })
        return dados_brutos

    def extrair_todas_paginas(self, caminho_pdf: Path) -> list:
        todas_as_paginas = []
        try:
            with open(caminho_pdf, "rb") as f:
                leitor = pypdf.PdfReader(f)
                for num_pagina, pagina in enumerate(leitor.pages):
                    texto_pagina = pagina.extract_text()
                    # Verifica se a página tem texto legível
                    if texto_pagina and texto_pagina.strip():
                        todas_as_paginas.append({
                            "numero_pagina": num_pagina + 1,
                            "texto": texto_pagina.strip()
                        })
        except Exception as e:
            print(f"Erro ao ler {caminho_pdf}: {e}")
        return todas_as_paginas