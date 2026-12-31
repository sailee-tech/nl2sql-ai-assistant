import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import database, llm as llm_module, service
from .context import TABLES, link_tables


class Turn(BaseModel):
    question: str = Field(max_length=500)
    sql: str = Field(max_length=2000)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    history: list[Turn] = Field(default_factory=list, max_length=5)
    candidates: int = Field(default=1, ge=1, le=5)


def create_app(db_path: str | None = None, llm=None) -> FastAPI:
    path = db_path or os.getenv("DB_PATH", "data/bank.db")

    @asynccontextmanager
    async def lifespan(app):
        if not Path(path).exists():
            database.build(path)
        app.state.llm = llm or llm_module.build_llm()
        yield

    app = FastAPI(title="Ask Your Database", lifespan=lifespan)

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @app.get("/health")
    def health():
        return {"status": "ok", "provider": app.state.llm.name}

    @app.get("/schema")
    def schema():
        return {"schema": [t[0] for t in TABLES.values()], "examples": list(llm_module.EXAMPLES)}

    @app.post("/ask")
    def ask(body: Question):
        try:
            result = service.consensus(body.question, app.state.llm, path,
                                       [h.model_dump() for h in body.history], body.candidates)
            result["tables_considered"] = link_tables(body.question)
            service.audit(body.question, result)
            return result
        except Exception:
            logging.exception("ask failed")
            raise HTTPException(502, "SQL generation failed. Check HF_TOKEN and LLM_MODEL.")

    return app


app = create_app()
