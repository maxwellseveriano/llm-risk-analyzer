import os
from pathlib import Path

import yaml
from dotenv import load_dotenv


def carregar_config(caminho: str = "config/config.yml") -> dict:
    """Carrega o YAML e resolve referências no formato ${VARIAVEL}."""
    load_dotenv()
    config_path = Path(caminho)

    with config_path.open("r", encoding="utf-8") as arquivo:
        config = yaml.safe_load(arquivo) or {}

    api_key = config.get("llm", {}).get("api", {}).get("api_key")
    if api_key == "${OPENAI_API_KEY}":
        config["llm"]["api"]["api_key"] = os.getenv("OPENAI_API_KEY", "")

    return config