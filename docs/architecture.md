# Architecture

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
        R -->|"needs revision (max N)"| W
        R -->|"approved"| E["Exporter"]
    end

    S -->|"queries"| T["Tavily Search API"]
    P -.-> L["LLM (OpenAI-compatible)"]
    SM -.-> L
    W -.-> L
    R -.-> L
    E --> O[("outputs/job_id: report.md, report.pdf, trace.json")]
    API -->|"GET /research/id/report"| O
```

| Node | Role |
|---|---|
| Planner | Splits the topic into tasks, each with 1-3 search queries |
| Search | Runs every query on Tavily, collects `{title, url, content}` |
| Dedupe | Drops same-URL and near-identical sources (TF-IDF cosine >= threshold), merges task links, numbers sources `[1..n]` |
| Summarize | Per task, writes cited findings using only that task's sources |
| Writer | Produces the report; the References section is generated from real sources, not by the LLM |
| Reviewer | LLM review + deterministic checks (required sections, invalid citation numbers); loops back to Writer up to `MAX_REVISIONS` |
| Exporter | Saves `.md`, `.pdf` and `trace.json` (plan, sources, findings, review) |
