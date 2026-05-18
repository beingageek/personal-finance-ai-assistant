# Personal Finance AI Assistant — Project Overview

## Goals

Build a fully local, privacy-first personal finance assistant that:

- Ingests bank statements from multiple banks in PDF format
- Parses and normalizes transaction records using a local LLM
- Stores all data in a portable SQLite database
- Exposes an AI-powered conversational interface for financial analysis
- Syncs data to a visualization tool (Firefly III / Grafana / Metabase) on demand
- Runs entirely on local hardware with no cloud dependency for sensitive data

---

## Architecture Overview

```
PDFs (various banks)
       │
       ▼
┌───────────────────────────────────────┐
│      Ingestion Agent                  │  ← Triggered by user prompt
│  MCP Tools:                           │
│  - list_pdf_files()                   │
│  - extract_text(file)                 │  ← pdfplumber
│  - parse_transactions_from_file(file) │  ← Local LLM call
│  - write_to_db(records)               │  ← SQLite
└─────────────┬─────────────────────────┘
              │
              ▼
     ┌─────────────────┐
     │  SQLite Database│  ← Source of truth
     └────────┬────────┘
              │
     ┌────────┴────────────────────┐
     │                             │
     ▼                             ▼
┌─────────────────────┐   ┌─────────────────────┐
│    Query Agent      │   │    Sync Script       │
│  MCP Tools:         │   │  (run on demand)     │
│  - get_transactions │   │  SQLite → Firefly III│
│  - get_summary      │   │  via REST API        │
│  - get_trends       │   └──────────┬──────────┘
│  - search_merchant  │              │
└─────────┬───────────┘              ▼
          │                 ┌─────────────────────┐
          ▼                 │  Firefly III /       │
     Local LLM Server       │  Grafana / Metabase  │
  (analysis & response)     │  (visualization only)│
                            └─────────────────────┘
```

---

## Process Flow

### Phase 1 — Ingestion Pipeline

1. User provides a prompt such as: *"Parse all PDFs in data/statements and store transactions."*
2. The **Ingestion Agent** is invoked with a set of MCP tools.
3. The agent calls `list_pdf_files()` to enumerate all PDFs in the target folder.
4. For each PDF:
   - `parse_transactions_from_file(file)` runs `pdfplumber` to pull raw text from the document.
   - The raw text is sent to the local LLM with a structured extraction prompt.
   - The LLM returns a normalized JSON array of transactions: `[{date, description, amount, type, account}]`.
   - `write_to_db(records)` inserts the records into SQLite, using a deduplication hash to prevent duplicates on re-import.
5. The agent reports a summary: files processed, records inserted, any failures.

### Phase 2 — Conversational Analysis

1. User asks a question: *"How much did I spend on groceries last quarter?"*
2. The **Query Agent** is invoked with a separate set of MCP tools scoped to read-only database access.
3. The agent calls the appropriate tool (e.g., `get_transactions(category="Groceries", start="2024-07-01", end="2024-09-30")`).
4. Results are returned to the LLM context.
5. The LLM interprets, summarizes, and responds to the user in natural language.
6. Multi-step questions trigger multiple tool calls in sequence within the same session.

### Phase 3 — Visualization (On Demand)

1. User can export the data from the SQLite database to a CSV or spreadsheet.
2. The spreadsheet can then be imported to Firefly III using the data importer.
3. Grafana can also be to connect to the SQLite Finances Database.
4. Firefly III / Grafana is used purely for visual dashboards, trend charts, and budget views.

---

## Agent Design

### Ingestion Agent
| Property | Detail |
|---|---|
| Trigger | User prompt or scheduled task |
| Tools | list_pdf_files, extract_text, parse_transactions, write_to_db |
| LLM role | Transaction extraction and normalization |
| Output | Populated SQLite database |
| Runs | Periodically when new statements are available |

### Query Agent
| Property | Detail |
|---|---|
| Trigger | User conversational prompt |
| Tools | get_transactions, get_monthly_summary, get_category_trends, search_merchant |
| LLM role | Reasoning, analysis, and natural language response |
| Output | Conversational answers and insights |
| Runs | On demand, continuously |

---

## Suggested Enhancements

### Short Term
- **Automatic category inference** — During ingestion, ask the LLM to assign a spending category (Groceries, Dining, Transport, etc.) based on the merchant description. Store this in the database so the Query Agent can filter by category without needing to re-classify at query time.
- **Multi-account awareness** — Tag each transaction with the source account/bank so you can ask cross-account questions like *"show all transactions across all accounts for January."*
- **Deduplication fingerprinting** — Generate a hash of `date + amount + description + account` and store it as a unique key, so re-importing the same PDF does not create duplicate records.

### Medium Term
- **Recurring transaction detection** — A periodic agent job that identifies recurring charges (subscriptions, rent, utilities) and flags new or changed amounts.
- **Budget rules engine** — Define spending limits per category in a config file; the Query Agent can proactively alert you when you are approaching or have exceeded a budget.
- **Natural language ingestion trigger** — Instead of a fixed folder path, tell the agent *"parse the three new statements I downloaded this week"* and let it figure out which files are new based on SQLite import history.
- **Multi-format input** — Extend beyond PDFs to support CSV exports from banks that offer them, reducing LLM parsing overhead for those institutions.

### Long Term
- **Trend forecasting** — Use historical patterns to project next month's spending in each category.
- **Anomaly detection** — Flag unusual transactions (unexpected merchants, atypical amounts, out-of-pattern timing) for review.
- **Web UI** — A lightweight local web interface (FastAPI + simple frontend) to interact with both agents without needing a terminal.
- **Voice interface** — Integrate a local STT/TTS layer so you can ask questions verbally.

---

## Privacy and Security Principles

- All data remains local at all times. No financial data is sent to any cloud service.
- Local LLM server (LM Studio, Ollama, etc.) runs entirely on the host machine.
- SQLite database is stored locally and can be encrypted at rest using SQLCipher if desired.
- Firefly III runs as a local Docker container; no external network access required.
- MCP server is not exposed to the internet; it listens only on localhost or the Docker internal network.
