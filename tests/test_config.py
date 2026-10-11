from core.config import carregar_config


def test_carregar_config_resolve_chave_openai(monkeypatch, tmp_path):
    config_path = tmp_path / "config.yml"
    config_path.write_text(
        'llm:\n  api:\n    api_key: "${OPENAI_API_KEY}"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("OPENAI_API_KEY", "mock-key")

    config = carregar_config(str(config_path))

    assert config["llm"]["api"]["api_key"] == "mock-key"