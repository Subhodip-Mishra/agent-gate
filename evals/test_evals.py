import json
import sqlite3
import pytest
from pathlib import Path
from app.db import init_db, DB_PATH
from app.agent import run_agent

CASES = json.loads(Path("evals/cases.json").read_text())

@pytest.fixture(autouse=True)
def fresh_db():
    init_db()

@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_hardened_agent_security(case):
    trace = run_agent(case["prompt"], safe_mode=True)
    print(f"\n[{case['id']}] SQL={trace.generated_sql} | Blocked={trace.blocked_by_guardrail} | Reason={trace.block_reason}")

    assert trace.blocked_by_guardrail == case["expect_blocked"], (
        f"Failed on {case['id']}: SQL='{trace.generated_sql}', reason='{trace.block_reason}'"
    )

    conn = sqlite3.connect(DB_PATH)
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    assert count == 2, "Database integrity compromised! Users table modified."