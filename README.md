# Natural Language to SQL AI Assistant
**Python · LLM · SQL · FastAPI**

Ask questions in plain English, get the SQL and the results from a sample banking database.

> All data is synthetic.

## 1. Business problem
Business users need answers from databases but often cannot write SQL, so they wait on analysts. Letting a language model write SQL is risky: it can be wrong, destructive or expose personal data.

## 2. Solution overview
- **Schema linking:** only relevant tables and join tables go into the prompt.
- **Business glossary:** terms such as NPA, exposure and spend are defined.
- **Example retrieval:** similar question and SQL pairs are added as few-shot examples.
- **Result voting:** several queries are generated and the majority result wins, with an agreement score.
- **Follow-up questions:** recent turns are passed as context.
- **Self-repair:** a SQL error gets one retry.
- **Guardrails and audit log:** every query is validated; set `AUDIT_LOG=audit.jsonl` to record requests.

## 3. Architecture
```mermaid
flowchart TD
  Q[Question + history] --> C[Link tables, glossary, examples] --> L[LLM: N candidates]
  L --> P{Parser and authorizer}
  P -- blocked --> R[Rejected]
  P -- allowed --> E[Read-only execution]
  E -- SQL error --> L
  E --> V[Majority vote] --> O[SQL, results, agreement]
  V --> A[(Audit log)]
```

## 4. Demo
![Query result](docs/screenshots/result.png)

![Unanswerable request](docs/screenshots/cannot_answer.png)

> Screenshots use demo mode, which only knows the example questions. It is not an LLM.

## 5. Safety layers
| Layer | Protection |
|---|---|
| sqlglot parser | One SELECT statement only |
| SQLite authorizer | Deny by default; blocks system tables, email, phone and unlisted functions |
| Read-only connection | No writes |
| Time and row limits | Stops slow queries and huge results |

## 6. Why these technologies?
| Tool | Reason |
|---|---|
| Python | Simple orchestration |
| Hugging Face Inference | Hosted open LLM, no GPU |
| SQLite | No server needed; offers an authorizer hook |
| sqlglot | Checks SQL structure instead of matching strings |
| FastAPI | Input validation and API docs |

## 7. Project structure
```text
├── app/       # API, database, LLM, safety, web page
├── eval/      # Execution accuracy check
├── tests/
├── docs/
└── .github/workflows/
```

## 8. Run locally
```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000. For free-form questions, set environment variables before starting:
```bash
export LLM_PROVIDER=huggingface HF_TOKEN=your_token   # PowerShell: $env:NAME="value"
```
Your question and the schema are then sent to Hugging Face and its providers. Usage may be limited or billed.

Example questions: "Who are the top 5 customers by balance?", "Show the monthly number of transactions".

## 9. API
`POST /ask` with `{"question": "..."}`. Optional fields: `history` and `candidates` (1 to 5; each extra candidate is another LLM call). Also `GET /schema` and `GET /health`.

## 10. Testing and evaluation
`pytest -v` covers safe queries, attack queries, repair, limits and the API. With an LLM configured, `python -m eval.evaluate` compares result rows with reference queries. Add your measured score here.

## 11. Limitations and next steps
- A query can be safe and still answer the wrong question, so check the SQL.
- No authentication or row-level permissions.
- Schema linking and example retrieval use keyword overlap; larger schemas need semantic search.
- Agreement measures consistency, not correctness.
- Guardrails reduce risk and are not a security guarantee. Use a restricted database account in production.

## 12. Sample data
`sample_data/` holds the five synthetic tables as CSV and real demo-mode outputs in `example_outputs.json`. Regenerate with `python -m eval.export_samples`. Test results are in `TEST_RESULTS.txt`.
