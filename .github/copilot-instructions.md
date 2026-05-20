# Diretrizes do Projeto de TCC (Análise de Risco com IA)

- **Linguagem:** Python 3.10+ utilizando Programação Orientada a Objetos (POO).
- **Abordagem:** Código modular, desacoplado e focado em Arquitetura Limpa.
- **Testes:** Todo script gerado deve ter um arquivo correspondente em `tests/` usando `pytest` e `unittest.mock` para isolar chamadas de rede/IA.
- **Estilo:** Siga estritamente o PEP 8. Evite gerar códigos longos com comentários `# TODO`. Prefira código funcional e completo.
- **Tratamento de Contexto:** Como os relatórios financeiros são longos, priorize sempre a filtragem prévia de strings por palavras-chave antes de enviar dados para as LLMs.