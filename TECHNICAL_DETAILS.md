# Personal Finance AI Assistant — Technical Reference

## Technology Stack

### AI / LLM Layer

| Component | Technology | Notes |
|---|---|---|
| LLM Backend | Local LLM Server | e.g., LM Studio, Ollama. Runs on host machine or Docker |
| Primary Model | `qwen3.5`, `ministral3`, etc. | Strong tool-calling support recommended |
| Extraction Model | Same LLM instance | Use a fast model variant for bulk PDF parsing |
| Model Protocol | OpenAI-compatible API | Accessed from Docker via `host.docker.internal` |

---

### MCP Layer

| Component | Technology | Notes |
|---|---|---|
| MCP Framework | [MCP Python SDK](https://github.com/anthropics/anthropic-mcp) | Official SDK; supports stdio and SSE transports |
| MCP Server Runtime | Python 3.12 | Runs inside Docker container |
| Transport | `stdio` (default) or `SSE` over HTTP | SSE preferred for UI integration |
| Tool Definitions | Python functions decorated with `@server.tool()` | Auto-generates tool schema from type hints and docstrings |

#### MCP Tools — Ingestion Agent

```
list_pdf_files(directory: str) → list[str]
parse_transactions_from_file(filepath: str) → list[Transaction]
parse_transactions_from_text(text: str) → list[Transaction]
write_to_db(transactions: list[Transaction], source_file: str) → dict
delete_transactions_from_db(transaction_ids: list[int]) → str
```

#### MCP Tools — Query Agent

```
get_transactions(start_date: str, end_date: str, category: str?) → list[Transaction]
get_monthly_summary(year: int, month: int) → Summary
get_category_trends(category: str, months: int) → list[MonthlyTotal]
search_merchant(name: str) → list[Transaction]
get_accounts() → list[Account]
get_invalid_debit_credit_transactions(start_date: str, end_date: str, account: str, category: str) → str
get_transaction_aggregates(start_date: str, end_date: str, account: str) → str
```

---

### Data Layer

| Component | Technology | Notes |
|---|---|---|
| Primary Database | SQLite 3 | Single file, portable, no server required |
| ORM / Query Layer | `sqlalchemy` + raw SQL | SQLAlchemy for schema management; raw SQL for complex queries |
| Migrations | `alembic` | Schema version control as the project evolves |
| Encryption (optional) | SQLCipher via `pysqlcipher3` | At-rest encryption if desired |

#### Database Schema

```sql
-- Core transaction table
CREATE TABLE transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    hash        TEXT UNIQUE NOT NULL,        -- dedup key: sha256(date+amount+description+account)
    date        TEXT NOT NULL,               -- ISO 8601: YYYY-MM-DD
    description TEXT NOT NULL,              -- raw merchant string
    amount      REAL NOT NULL,              -- positive = credit, negative = debit
    type        TEXT NOT NULL,              -- 'debit' | 'credit'
    category    TEXT,                       -- LLM-inferred category
    account     TEXT NOT NULL,             -- source account identifier
    source_file TEXT,                      -- original PDF filename
    synced      INTEGER DEFAULT 0,         -- 0 = not synced to Firefly, 1 = synced
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Account registry
CREATE TABLE accounts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    name         TEXT NOT NULL,
    bank         TEXT,
    account_type TEXT    -- 'checking' | 'savings' | 'credit'
);
```

---

### PDF Processing

| Component | Technology | Notes |
|---|---|---|
| Text extraction | `pdfplumber` | Best for table-heavy bank statements |
| Fallback OCR | `pytesseract` + `pdf2image` | For scanned/image-based PDFs |
| Image PDF detection | `pdfplumber` page analysis | Detect if page has no text layer |

#### Extraction Strategy

```
1. Try pdfplumber text extraction
2. If text content < threshold → assume scanned → use OCR fallback
3. Send extracted text to local LLM with structured prompt
4. Validate JSON response against Transaction schema (pydantic)
5. Reject malformed records, log for manual review
```

---

### Visualization Layer

| Option | Technology | Use Case |
|---|---|---|
| Primary (budgeting) | [Firefly III](https://www.firefly-iii.org/) | Full-featured budgeting, categories, recurring transactions |
| Alternative (dashboards) | [Grafana](https://grafana.com/) + SQLite plugin | Custom charts, time-series analysis, flexible queries |
| Alternative (BI) | [Metabase](https://www.metabase.com/) | Point-and-click analytics, no SQL required |

Firefly III is recommended as the primary visualization tool due to its purpose-built finance features. Grafana is a strong alternative if you prefer custom dashboards without the budgeting overhead.

---

### Sync Layer

| Component | Technology | Notes |
|---|---|---|
| Firefly III Data Importer | `fireflyiii-data-importer` Docker image | Provides a UI to upload custom spreadsheet/CSV into Firefly III |

---

### UI / Client Layer

| Option | Technology | Notes |
|---|---|---|
| Option A (recommended) | [LM Studio](https://lmstudio.ai/) / [Open WebUI](https://github.com/open-webui/open-webui) | Full-featured local chat UI, OpenAI-compatible |
| Option B | [AnythingLLM](https://useanythingllm.com/) | Supports MCP, good for local agent workflows |
| Option C | Custom FastAPI + simple HTML/JS | Full control, more development effort |
| Option D | Terminal (for development) | Direct Python CLI for testing and debugging |

LM Studio or Open WebUI are recommended starting points — they provide OpenAI-compatible endpoints, a clean interface, and growing MCP compatibility.

---

### Infrastructure

| Component | Technology | Notes |
|---|---|---|
| Containerization | Docker + Docker Compose | llama.cpp, MCP server, Firefly III, Grafana all containerized |
| LLM Host (Optional) | Local LLM Server on bare metal | Not containerized, could be easier to integrate |
| Networking | Docker bridge network | Services communicate stricyly internally, no public internet access; llama.cpp or Open WebUI accessed via host |
| Volume mounts | Named Docker volumes + bind mounts | SQLite and PDFs files are copied between host and containers for portability and access control |

---

## Folder Structure

```
llm-mcp-app/
├── docker-compose.yml
├── docker-compose-dual.yml       # If running dual llama.cpp instances
├── main.py                       # MCP server entrypoint (FastAPI + SSE)
├── requirements.txt
├── Dockerfile
├── .env                          # secrets and config (never commit)
├── .env.example                  # template for setup
│
├── docker-grafana/
│   └── exports/                  # Custom Dockerfile for Grafana with SQLite plugin
│
├── data/
│   ├── database/                 # finance.db lives here (SQLite)
│   ├── exports/                  # CSV exports
│   ├── firefly_data/             # firefly.db that stores Firefly III information
│   ├── llm_model/                # drop LLM GGUF files here to be used inside containers
│   └── statements/               # drop PDFs here for ingestion
│
├── logs/
│   └── mcp_server.log            # Logs created if running main.py outside Docker
│
├── mcp_server/
│   ├── tools/
│   │   ├── ingestion.py          # ingestion agent tools (@server.tool())
│   │   └── query.py              # query agent tools (@server.tool())
│   ├── parsers/
│   │   ├── pdf_extractor.py      # pdfplumber wrapper
│   │   └── ocr_extractor.py      # pytesseract fallback
│   ├── db/
│   │   ├── schema.py             # SQLAlchemy models
│   │   ├── queries.py            # reusable query functions
│   │   └── migrations/           # alembic migration files
│   └── utils/
│       ├── dedup.py              # transaction hashing
│       └── ollama_client.py      # OpenAI-compatible LLM client
│
├── scripts/
│   ├── copy_db_file.sh           # Linux script to copy SQLite DB from container to host
│   ├── copy_firefly_db.sh        # Linux script to copy Firefly DB from host to container
│   ├── setup.sh                  # Linux script to create files for first time use
│   ├── setup_network.sh          # Linux script to create firewall/IP tables rules
│   ├── cleanup_network.sh        # Linux script to clean up firewall/IP tables
│   └── verify_network.sh         # Linux script to verify Docker network
│
└── test/
    ├── gen_statements.py         # To generate sample PDF statements for testing
    ├── llm_api_eval.py           # To evaluate different LLMs for text parsing
    ├── llm_mcp_eval.py           # To evaluate different LLMs via MCP for text parsing
    └── llm_api_test.py           # To test LLM responsiveness and performance
```

---

## Environment Variables

```env
# Local LLM Server (e.g., LM Studio, Ollama)
LLM_BASE_URL=http://localhost:1234
LLM_MODEL=local-model
LLM_EXTRACTION_MODEL=local-model

# Database (relative to project root)
SQLITE_DB_PATH=data/database/finance.db

# MCP Server
MCP_PORT=8080
PDF_INPUT_DIR=data/statements

# Firefly III
FIREFLFIREFLY_APP_KEY=your_firefly_db_key
FIREFLY_AUTH_TOKEN=your_token_here

# Grafana
GRAFANA_ADMIN_PASSWORD=changeme
```

---

## Key Python Dependencies

```txt
# MCP
mcp>=1.0.0

# PDF Processing
pdfplumber>=0.11.0
pdf2image>=1.17.0
pytesseract>=0.3.10

# LLM Client
httpx>=0.27.0          # LLM API calls
pydantic>=2.0.0        # response validation / schemas

# Database
sqlalchemy>=2.0.0
alembic>=1.13.0

# Utilities
python-dotenv>=1.0.0
loguru>=0.7.0          # structured logging
tenacity>=8.0.0        # retry logic for LLM calls
```

---

## Development Notes

- Always validate LLM JSON output with Pydantic before writing to the database. LLMs occasionally hallucinate fields or misformat dates.
- Add retry logic (tenacity) around LLM API calls — local models can be slow on first load.
- Process PDFs sequentially, not in parallel, to avoid overwhelming the local LLM with concurrent requests.
- Log every extraction result (success, partial, failure) to a file so you can review and manually correct missed transactions.
- Test your extraction prompt against at least 3-4 different bank statement formats before considering it stable.
