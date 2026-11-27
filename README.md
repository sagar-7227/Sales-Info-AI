# SalesIntel AI

Evidence-backed company sales research app built with **FastAPI**, **LangGraph**, **Groq** (OpenAI-compatible API), and **Treg**.

Given a company name, a deterministic LangGraph supervisor runs four stages in sequence—web discovery, company intelligence, people lookup, and report synthesis—while enforcing URL safety, contact-data redaction, call/spend budgets, and citation validation.

---

## Architecture & Complete Flow

```mermaid
flowchart TD
    UI["Browser UI (templates/index.html + static/script.js)"] -->|"GET /health"| Health["FastAPI /health (main.py)"]
    Health -->|"demo flag from .env"| UI
    UI -->|"POST /research {company_name}"| API["FastAPI /research (main.py)"]
    API -->|"Validate input & check keys if DEMO_MODE=false"| Valid["guardrails.valid_company"]
    Valid --> Graph["run_research (graph.py)"]

    Graph --> Start(["START"]) --> Sup{"LangGraph supervisor"}
    Sup -->|"1. web"| Web["web node"]
    Web -->|"Treg.search + public_data"| Treg1["Treg API (treg.to)"]
    Web -->|"Extract official HTTPS URL"| Groq1["Groq LLM (qwen/qwen3.8-27b)"]
    Web -->|"safe_url + host check -> Treg.scrape"| Treg1
    Web --> Sup

    Sup -->|"2. company"| Comp["company node"]
    Comp -->|"Treg.company + public_data"| Treg2["Treg API"]
    Comp --> Sup

    Sup -->|"3. people"| People["people node"]
    People -->|"Treg.people + public_data"| Treg3["Treg API"]
    People --> Sup

    Sup -->|"4. writer"| Writer["writer node"]
    Writer -->|"Synthesize cited brief"| Groq2["Groq LLM"]
    Writer -->|"Verify [id] citations & block URLs/emails"| Sup

    Sup -->|"5. end"| End(["END"])
    End -->|"report, evidence, warnings, calls, treg_cost_usd"| UI
```

---

## Screenshots

### Workspace Home (`http://127.0.0.1:8080/`)
![SalesIntel AI Home](docs/ui-home.png)

### Completed Live Research Brief (`Notion`)
![SalesIntel AI Research Report](docs/ui-report.png)

### Interactive API Documentation (`http://127.0.0.1:8080/docs`)
![SalesIntel AI FastAPI Docs](docs/api-docs.png)

---

## Features

- **Deterministic 4-stage LangGraph workflow** (`web` → `company` → `people` → `writer`) with bounded recursion (`GRAPH_RECURSION_LIMIT`).
- **Groq LLM integration** via the OpenAI-compatible SDK (`GROQ_BASE_URL`, default model `qwen/qwen3.8-27b`).
- **Treg tool gateway** with per-run budget cap (`TREG_MAX_USD`), call limit (`TREG_MAX_CALLS`), idempotency keys, and optional per-tool overrides.
- **Safety guardrails**:
  - Strict company name validation (`valid_company`).
  - HTTPS-only non-IP/non-local URL verification (`safe_url`) and search-result host matching before scraping.
  - Contact/token scrubbing (`public_data`) before evidence reaches the LLM.
  - Report citation (`[1]`, `[2]`, ...) and no-URL/no-email output checks in the writer node.
- **Demo mode (`DEMO_MODE=true`)**: Works offline with fictional sample data and zero external API calls.
- **Web UI & Markdown export**: Clean frontend at `/` with stage progress, evidence viewer, Treg call log, and `.md` download.

---

## Project Structure

```text
sales-info-ai/
├── main.py              # FastAPI app, routes (/, /health, /research), Uvicorn entrypoint
├── graph.py             # LangGraph StateGraph workflow and Groq LLM calls
├── treg_tools.py        # Treg HTTP client with budget/call caps & tool configuration
├── guardrails.py        # Input validation, HTTPS URL checks, contact data redaction
├── config.py            # Single .env loader and typed env accessors
├── requirements.txt     # Python dependencies
├── .env.example         # Template for all environment variables
├── .gitignore
├── docs/                # README screenshots
├── templates/
│   └── index.html       # Web UI template
└── static/
    ├── script.js        # Frontend fetch, stage updates, Markdown export
    └── style.css        # UI styling
```

---

## Quick Start

### 1. Create and activate a virtual environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure `.env`

```bash
cp .env.example .env
```

- **Demo mode (default):** Leave `DEMO_MODE=true` to test the UI and workflow without API keys.
- **Live mode:**
  1. Get a free-tier API key from [Groq Console](https://console.groq.com) and set `GROQ_API_KEY`.
  2. Create a team API key in [Treg](https://treg.to) (**Team → API Keys → Create key**) and set `TREG_API_KEY`.
  3. Set `DEMO_MODE=false` in `.env`.

### 3. Run the server

```bash
python main.py
```

Open **http://127.0.0.1:8000** in your browser (interactive API docs at **http://127.0.0.1:8000/docs**).

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Renders the SalesIntel AI web interface. |
| `GET` | `/health` | Returns `{"status": "ok", "demo": <bool>}`. |
| `POST` | `/research` | Accepts `{"company_name": "..."}` and returns the research report, warnings, evidence rows, completed stages, and Treg call/cost log. |

---

## Environment Variables

All configuration is read from `.env` via [config.py](config.py):

| Variable | Default | Purpose |
|---|---|---|
| `DEMO_MODE` | `true` | `true` uses offline fictional data; `false` calls Treg and Groq. |
| `APP_HOST` | `127.0.0.1` | Server bind host when running `python main.py`. |
| `APP_PORT` | `8000` | Server port. |
| `APP_RELOAD` | `false` | Enable Uvicorn auto-reload on `.py` file changes. |
| `GROQ_API_KEY` | *(empty)* | Groq API key (required when `DEMO_MODE=false`). |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | Groq OpenAI-compatible base URL. |
| `GROQ_MODEL` | `qwen/qwen3.8-27b` | Groq chat model ID. |
| `LLM_TEMPERATURE` | `0` | Sampling temperature for Groq calls. |
| `LLM_TIMEOUT` | `45` | LLM request timeout in seconds. |
| `LLM_MAX_RETRIES` | `0` | LLM client retry count. |
| `LLM_MAX_INPUT_CHARS` | `30000` | Maximum JSON evidence characters sent per LLM call. |
| `GRAPH_RECURSION_LIMIT` | `15` | LangGraph recursion cap. |
| `TREG_API_KEY` | *(empty)* | Treg team API key (required when `DEMO_MODE=false`). |
| `TREG_BASE_URL` | `https://treg.to` | Treg API base URL. |
| `TREG_MAX_USD` | `0.20` | Maximum Treg spend per research run (USD). |
| `TREG_MAX_CALLS` | `4` | Maximum Treg API calls per research run. |
| `TREG_TIMEOUT` | `75` | HTTP timeout for Treg requests in seconds. |
| `TREG_SEARCH_TOOL` / `_METHOD` / `_BODY` | `treg.web.search` / `POST` / *(empty)* | Override Treg web search tool, HTTP method, or JSON body template. |
| `TREG_SCRAPE_TOOL` / `_METHOD` / `_BODY` | `treg.web.extract` / `POST` / *(empty)* | Override Treg web scrape tool, HTTP method, or JSON body template. |
| `TREG_COMPANY_TOOL` / `_METHOD` / `_BODY` | *(empty)* / `POST` / *(empty)* | Optional dedicated Treg company enrichment endpoint (defaults to targeted `treg.web.search`). |
| `TREG_PEOPLE_TOOL` / `_METHOD` / `_BODY` | `treg.people.search` / `POST` / *(empty)* | Override Treg people lookup tool, HTTP method, or JSON body template. |
| `COMPANY_MIN_LEN` | `2` | Minimum allowed company name length. |
| `COMPANY_MAX_LEN` | `100` | Maximum allowed company name length. |
| `PUBLIC_DATA_MAX_LIST` | `15` | Max list items kept when sanitizing evidence. |
| `PUBLIC_DATA_MAX_STR` | `10000` | Max string length kept when sanitizing evidence. |
