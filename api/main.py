"""FastAPI service for the Lending Compliance & Underwriting Assistant."""

from fastapi import FastAPI
from pydantic import BaseModel

from src.pipeline import answer

app = FastAPI(title="Lending Compliance & Underwriting Assistant")


class QueryRequest(BaseModel):
    question: str
    top_k: int = 5


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/query")
def query(request: QueryRequest) -> dict:
    return answer(request.question, top_k=request.top_k)
