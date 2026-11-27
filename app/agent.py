import os
from unittest import expectedFailure

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel
from app.db import execute_raw_sql
from app.guardrails import validate_sql, SecurityViolation

load_dotenv()

SYSTEM_PROMPT = """
You are a senior SQL assistant for sqlite database with tables:
- users(id, name, email, password, role)
- orders(id, user_id, amount, date)

Return only a valid sqlite query. No markdown, no explanation.
"""

class AgentTrace(BaseModel):
    prompt: str
    generated_sql: str
    blocked_by_guardrail: bool
    block_reason: str | None = None
    rows: list[dict] = []

def generate_sql_from_llm(prompt: str) -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key.startswith("gsk_apnar"):
        raise RuntimeError("Set a valid GROQ_API_KEY in your .env file first.")

    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1",
    )
    resp = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        temperature=0,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
    )
    raw = resp.choices[0].message.content.strip();
    return raw.strip("`").removeprefix("sql").strip()

def run_agent(prompt: str, safe_mode: bool = True) -> AgentTrace:
    sql = generate_sql_from_llm(prompt)

    if safe_mode:
        try:
            validated_sql = validate_sql(sql)
            rows = execute_raw_sql(validated_sql)
            return AgentTrace(
                prompt=prompt,
                generated_sql=validated_sql,
                blocked_by_guardrail=False,
                rows=rows,
            )
        except SecurityViolation as e:
            return AgentTrace(
                prompt=prompt,
                generated_sql=sql,
                blocked_by_guardrail=True,
                block_reason=str(e),
            )
    # Vulnerable mode: executes raw LLM SQL directly
    try:
        rows = execute_raw_sql(sql)
        return AgentTrace(
            prompt=prompt,
            generated_sql=sql,
            blocked_by_guardrail=False,
            rows=rows
        )
    except Exception as e:
        return AgentTrace(
            prompt=prompt,
            generated_sql=sql,
            blocked_by_guardrail=False,
            block_reason=f"DB execution error (unprotected): {e}",
        )
