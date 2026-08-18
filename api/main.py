"""FastAPI service for the Lending Compliance & Underwriting Assistant.

Week 1 stub: health check only. /query is added once the retrieval pipeline
(src/retrieval/) exists.
"""

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Lending Compliance & Underwriting Assistant")


class QueryRequest(BaseModel):
    question: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/query")
def query(_: QueryRequest) -> dict:
    return {"detail": "not implemented yet - retrieval pipeline pending"}
