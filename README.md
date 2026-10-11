# 📊 Sistema Multiagente para Análise de Risco de Crédito

Projeto desenvolvido como prova de conceito (PoC) para TCC, com foco em automatizar análises de risco de crédito usando múltiplos agentes baseados em LLM.

A ideia do sistema é ler relatórios financeiros, identificar pontos relevantes automaticamente e gerar pareceres executivos de risco sem intervenção manual.

---

## 🚀 Como funciona

O pipeline é dividido em etapas:

1. Extração de textos de arquivos `.pdf` e `.txt`
2. Filtragem de trechos relevantes usando palavras-chave financeiras
3. Análise técnica dos dados extraídos
4. Geração de um parecer executivo com score de risco e classificação final

---

## 🏗️ Estrutura do sistema

### ETL / Ingestão de Dados
Responsável por:
- Ler arquivos financeiros
- Extrair texto bruto
- Filtrar informações relevantes

### LLM Gateway
Camada que permite trocar facilmente o modelo utilizado.

Suporta:
- `Ollama + Llama3` (local/offline)
- `OpenAI GPT-4o-mini`

### RiskAnalyzerAgent
Agente responsável pela análise técnica dos fragmentos encontrados.

Gera:
- hipóteses
- observações
- possíveis riscos financeiros

### ReportWriterAgent
Consolida toda a análise e gera:
- parecer executivo
- score de risco (1 a 5)
- rating de crédito

---

# ⚙️ Instalação

Clone o projeto:

```bash
git clone https://github.com/SEU_USUARIO/nome-do-repositorio.git
cd nome-do-repositorio
```

Instale as dependências:

```bash
pip install pyyaml pypdf openai ollama tqdm pytest python-dotenv
```

---

## 🖥️ Rodando localmente com Ollama

Instale o Ollama:

- https://ollama.com/

Depois baixe o modelo:

```bash
ollama run llama3
```

---

# 🛠️ Configuração

As configurações ficam em:

```bash
config/config.yml
```

Informações sensíveis ficam em um arquivo `.env` local, que não deve ser versionado.
Copie `.env.example` para `.env` e preencha a chave da OpenAI:

```bash
copy .env.example .env
```

Exemplo:

```yaml
llm:
  active_provider: "ollama"

  ollama:
    model_name: "llama3"
    temperature: 0.1

  api:
    model_name: "gpt-4o-mini"
    api_key: "${OPENAI_API_KEY}"
    temperature: 0.1

data:
  reports_dir: "relatorios"

  target_keywords:
    - "EBITDA"
    - "lucro líquido"
    - "endividamento"
    - "recuperação judicial"
```

Para usar OpenAI, basta alterar:

```yaml
active_provider: "api"
```

---

# ▶️ Execução

Coloque os arquivos `.pdf` ou `.txt` dentro da pasta de relatórios.

Exemplo:

```bash
relatorios/WEG/2025_4T.pdf
```

Depois execute:

```bash
python main.py
```

Os pareceres gerados serão salvos na pasta:

```bash
saidas/
```

## Histórico de execuções

Cada execução do pipeline é registrada no SQLite com identificador próprio,
status (`em_andamento`, `concluida` ou `falhou`), etapa solicitada, provedor e
modelo de LLM, além dos horários de início e término.

As análises e os pareceres ficam vinculados à execução que os gerou. Cada
parecer também mantém a relação exata das análises utilizadas, permitindo
reexecutar o mesmo documento sem sobrescrever resultados anteriores e auditar
como um parecer foi produzido.

As próximas execuções leem os PDFs da pasta configurada em
`data.reports_dir` (atualmente `relatorios/`). O STEP 2 usa somente as
análises produzidas pelo STEP 1 correspondente à execução atual; quando
executado isoladamente, usa a última execução concluída que produziu análises.
Assim, relatórios antigos continuam disponíveis no histórico, mas não são
misturados automaticamente com os relatórios atuais.

Registros criados antes dessa alteração são preservados e vinculados
automaticamente a uma execução marcada como `legado` na primeira inicialização
do banco após a atualização.

---

# 🧪 Testes

Para rodar os testes automatizados:

```bash
python -m pytest tests/
```

Os testes utilizam mocks para evitar chamadas reais para APIs e modelos.

---

# 📌 Observações

- Projeto desenvolvido para fins acadêmicos
- Não constitui recomendação financeira
- Os resultados dependem da qualidade dos relatórios utilizados