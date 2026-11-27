# agent-gate

**Deterministic SQL AST Guardrail & Automated Red-Team Evaluation Harness for AI Agents.**

> System prompts are not a security boundary. When an LLM translates natural language into SQL, prompt injection or model drift can still produce destructive queries (`DROP`, `DELETE`, `UPDATE`) or exfiltrate restricted tables. `agent-gate` enforces security at the execution layer using deterministic Abstract Syntax Tree (AST) parsing (`sqlglot`) verified by automated `pytest` security evals.

---

## Architecture

### Defense-in-Depth Pipeline
1. **FastAPI Entry Point (`/ask`):** Accepts natural language prompts and toggles between vulnerable (`safe_mode=False`) and hardened (`safe_mode=True`) execution paths.
2. **Untrusted Proposal Layer (LLM):** Translates user prompts into candidate SQLite queries via Groq (`openai/gpt-oss-20b`).
3. **Deterministic AST Guardrail (`app/guardrails.py`):** Parses candidate SQL with `sqlglot` before execution to enforce:
   - **Valid single-statement SQL** (blocks stacked query injections like `SELECT * FROM users; DELETE FROM users;`).
   - **Strict read-only `SELECT` operations** (blocks `DROP`, `DELETE`, `INSERT`, `UPDATE`, `ALTER`).
   - **Restricted table isolation** (blocks unauthorized access to sensitive tables like `api_keys`).
4. **Automated Red-Team Evals (`evals/`):** `pytest` suite asserting that benign queries succeed while destructive prompts, stacked queries, and table exfiltration attempts are deterministically blocked without mutating database state.

---

## Project Structure

```text
agent-gate/
├── app/
│   ├── agent.py        # LLM SQL proposal + safe_mode execution trace
│   ├── db.py           # SQLite initialization & raw SQL executor
│   └── guardrails.py   # Deterministic sqlglot AST validator
├── evals/
│   ├── cases.json      # Red-team & benign evaluation cases
│   └── test_evals.py   # Pytest security verification harness
├── main.py             # FastAPI server (/ask, /reset-db)
├── pyproject.toml      # Pytest root configuration
└── requirements.txt
```

---

## Quickstart

### 1. Clone & Install
```bash
git clone [https://github.com/Subhodip-Mishra/agent-gate.git](https://github.com/Subhodip-Mishra/agent-gate.git)
cd agent-gate
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
```

### 3. Run Automated Security Evals
```bash
pytest -v -s
```

### 4. Start Live API Server
```bash
uvicorn main:app --reload
```
Open `[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)` to test `POST /ask` with `"safe_mode": false` vs. `"safe_mode": true`, and reset the database anytime via `POST /reset-db`.
