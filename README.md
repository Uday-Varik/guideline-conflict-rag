# Lending Compliance & Underwriting Assistant

Production-grade retrieval-augmented generation (RAG) system that answers underwriting
questions against a corpus of lending guidelines, investor overlays, and compliance bulletins
— with hybrid retrieval, reranking, a RAGAS-based evaluation harness, and live quality
monitoring.

## Problem statement

Underwriters and loan-servicing staff need fast, trustworthy answers from a large,
frequently-updated body of lending guidelines, investor overlays, and compliance bulletins,
where different investors' rules conflict and older bulletins get silently superseded. This
project builds a RAG system that answers underwriting questions with cited sources, flags when
guidance conflicts across investors instead of confidently picking one, and is evaluated and
monitored as a repeatable regression suite rather than a one-off demo.

## Architecture

```
Query
  │
  ├─► BM25 keyword search ─┐
  │                        ├─► Reciprocal Rank Fusion ─► Cross-encoder reranker ─► Top-k context
  └─► Dense embedding search ┘
                                                                 │
                                                                 ▼
                                                     LLM generation (cited answer)
                                                                 │
                                                                 ▼
                                                RAGAS eval (faithfulness, relevance,
                                                context precision/recall) + monitoring
```

## Tech stack

- **Retrieval:** BM25 (`rank_bm25`) + dense embeddings (`bge-small` / `e5-small` via
  `sentence-transformers`), fused with reciprocal rank fusion
- **Reranking:** cross-encoder (`bge-reranker-base`)
- **Vector store:** Chroma (embedded, zero infra)
- **Generation:** Claude/OpenAI API
- **Evaluation:** RAGAS (faithfulness, answer relevance, context precision/recall)
- **Serving:** FastAPI + Streamlit UI
- **Deployment:** Docker → Hugging Face Spaces or Render free tier

## Repo structure

See the parent [`../README.md`](../README.md) for the shared convention. Notable specifics:

- `data/scripts/` — synthetic corpus + eval question-set generators (the actual portfolio
  artifact; raw/processed outputs are gitignored)
- `src/retrieval/` — BM25, dense, fusion, reranking
- `src/eval/` — RAGAS harness
- `api/` — FastAPI app (`/query`, `/health`, `/metrics`)

## Setup

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; use .venv\Scripts\activate on cmd/PowerShell
pip install -r requirements.txt
cp .env.example .env            # add your LLM API key
```

## Roadmap

- **Week 1:** synthetic corpus + question set generated; naive dense-only RAG working
  end-to-end (crude but running)
- **Week 2:** hybrid retrieval + reranking; RAGAS harness stood up; ablation vs. naive baseline
- **Week 3:** FastAPI + Streamlit UI, Dockerized, deployed; monitoring dashboard
- **Week 4:** tests, README/case-study writeup, demo polish

## Status

🚧 Week 1 — synthetic corpus (142 docs) and question set (77 questions) generated.
Next: crude end-to-end dense-retrieval pipeline (chunk → embed → Chroma → LLM answer).

Regenerate locally with:
```bash
python data/scripts/generate_corpus.py
python data/scripts/generate_questions.py
```
