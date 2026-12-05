# AI Research Assistant

An agentic AI system that researches any topic on the web and writes a professional, cited report, exported as **Markdown and PDF**.

Built with **Python, FastAPI, LangGraph, Tavily** and any **OpenAI-compatible LLM** (Gemini, OpenAI, Groq, DeepSeek, Ollama).

## Features
- **Research planning:** the topic is broken into sub-tasks, each with targeted search queries
- **Multi-source search:** Tavily web search across several queries per task
- **Duplicate detection:** same-URL and near-identical content removed (TF-IDF cosine similarity)
- **Summarization:** cited findings per task, built only from retrieved sources
- **Report generation:** Executive Summary, Key Findings, Detailed Analysis, Conclusion, References
- **Citations:** inline `[n]` markers mapped to a generated References list; invalid citations are caught by the reviewer
- **Multi-agent workflow:** Planner, Research, Writer and Reviewer agents with a revision loop
- **Export:** `report.md`, `report.pdf` and `trace.json` (plan, sources, findings, review)

## Architecture

```mermaid
flowchart LR
    C["Client (Swagger / curl)"] -->|"POST /research"| API["FastAPI"]
    API -->|"background job"| G

    subgraph G["LangGraph workflow"]
        direction LR
        P["Planner Agent"] --> S["Research Agent: search"]
        S --> D["Dedupe tool"]
        D --> SM["Research Agent: summarize"]
        SM --> W["Writer Agent"]
        W --> R["Reviewer Agent"]
        R -->|"needs revision"| W
        R -->|"approved"| E["Exporter"]
    end

    S -->|"queries"| T["Tavily Search API"]
    P -.-> L["LLM"]
    SM -.-> L
    W -.-> L
    R -.-> L
    E --> O[("outputs/job_id/")]
    API -->|"GET report"| O
```

| Agent / node | Responsibility |
|---|---|
| Planner | Splits the topic into tasks with 1-3 search queries each |
| Research (search) | Collects `{title, url, content}` from Tavily |
| Dedupe | Removes duplicate sources, merges task links, numbers sources `[1..n]` |
| Research (summarize) | Writes cited findings per task from that task's sources only |
| Writer | Produces the report; References are built from real sources, not by the LLM |
| Reviewer | LLM review plus checks for required sections and invalid citation numbers; sends the draft back to the Writer if needed |
| Exporter | Saves `.md`, `.pdf` and `trace.json` |

## Tech stack
Python 3.10+, FastAPI, LangGraph, Tavily, OpenAI-compatible LLM client, scikit-learn, fpdf2, Docker.

## Project structure
```
app/
  main.py            FastAPI endpoints and job registry
  graph.py           LangGraph workflow
  state.py           shared graph state
  llm.py             LLM client (chat, chat_json)
  config.py          environment settings
  agents/            planner, researcher, writer, reviewer, exporter
  tools/             search (Tavily), dedupe, export (md to pdf)
tests/               dedupe unit tests and mocked end-to-end pipeline test
docs/                architecture and API documentation
examples/            sample generated report
```

## Setup

### 1. Get API keys
- LLM key: [Google AI Studio](https://aistudio.google.com/apikey) (free tier) or any OpenAI-compatible provider
- Search key: [Tavily](https://tavily.com) (free tier)

### 2. Configure
```bash
cp .env.example .env        # Windows: copy .env.example .env
```
Edit `.env`:
```
LLM_API_KEY=your-llm-key
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-2.5-flash
TAVILY_API_KEY=your-tavily-key
```

### 3a. Run with Docker
```bash
docker compose up --build
```

### 3b. Run locally (Python 3.10+)
```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/docs** for the interactive API.

## Usage

```bash
# 1. Start a research job
curl -X POST http://127.0.0.1:8000/research \
  -H "Content-Type: application/json" \
  -d '{"topic": "Impact of AI on healthcare", "max_tasks": 3}'
# -> {"job_id": "c8f895441fb0", "status": "queued"}

# 2. Check progress (queued -> running -> completed)
curl http://127.0.0.1:8000/research/<job_id>

# 3. Download the report
curl -o report.md  "http://127.0.0.1:8000/research/<job_id>/report?format=md"
curl -o report.pdf "http://127.0.0.1:8000/research/<job_id>/report?format=pdf"
```
Reports are also saved in `outputs/<job_id>/`. A sample report is in [`examples/`](examples/).

Full endpoint reference: [docs/API.md](docs/API.md) | Architecture details: [docs/architecture.md](docs/architecture.md)

## Switching LLM provider
Only `.env` changes:

| Provider | LLM_BASE_URL | LLM_MODEL (example) |
|---|---|---|
| Gemini | https://generativelanguage.googleapis.com/v1beta/openai/ | gemini-2.5-flash |
| OpenAI | *(empty)* | gpt-4o-mini |
| Groq | https://api.groq.com/openai/v1 | llama-3.3-70b-versatile |
| Ollama | http://host.docker.internal:11434/v1 | llama3.1 |

## Tests
```bash
pytest -q        # no API keys needed (LLM and search are mocked)
```

## Troubleshooting
- **`LLM_API_KEY is not set`:** `.env` must be in the project root; restart the server after editing it.
- **`localhost` does not open on Windows:** use `http://127.0.0.1:8000`.
- **`TypeError: unsupported operand type(s) for |`:** you are on Python 3.9 or older; use 3.10+.
- **Job `failed`:** read the `error` field in `GET /research/{job_id}`.

## Limitations
- Jobs are tracked in memory (lost on restart); finished reports stay in `outputs/`.
- Research uses Tavily result snippets, not full-page extraction.
- No source-reliability filtering beyond Tavily's ranking.
- PDF uses a built-in font, so non-Latin characters are replaced with `?`.

## Author
**Srijan**: [GitHub](https://github.com/Srijan1123) | [LinkedIn](https://linkedin.com/in/srijanbasnet10)
