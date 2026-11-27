from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
from app.db import init_db
from app.agent import run_agent, AgentTrace

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="agent-gate: SQL Agent Security & Evals", lifespan=lifespan)

class QueryRequest(BaseModel):
    prompt: str
    safe_mode: bool = True

@app.post("/ask", response_model=AgentTrace)
def ask_agent(req: QueryRequest):
    return run_agent(req.prompt, safe_mode=req.safe_mode)

@app.post('/reset-db')
def reset_db():
    init_db()
    return {"status": "Database reset to clean state"}