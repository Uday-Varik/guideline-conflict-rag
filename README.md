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
pip install -r requirements-dev.txt   # full local/eval deps; requirements.txt alone is the
                                       # lean runtime set actually installed in the container
cp .env.example .env            # add your LLM API key

python data/scripts/generate_corpus.py     # writes data/raw/corpus/, corpus_index.jsonl
python data/scripts/generate_questions.py  # writes data/raw/questions.jsonl
python -m src.build_index                  # embeds corpus into chroma_db/ (local, gitignored)
python -m src.try_retrieval                # retrieval-only smoke test, no API key needed

uvicorn api.main:app --reload              # requires ANTHROPIC_API_KEY in .env
```

### Docker

The image bakes in corpus generation + index build at build time (deterministic/seeded), so
the container is self-contained — no volumes or runtime generation step needed. Build context
must be the repo root, not `docker/`:

```bash
docker build -f docker/Dockerfile -t guideline-conflict-rag .
docker run -p 8000:8000 --env-file .env guideline-conflict-rag
```

## Roadmap

- **Week 1:** synthetic corpus + question set generated; naive dense-only RAG working
  end-to-end (crude but running)
- **Week 2:** hybrid retrieval + reranking; RAGAS harness stood up; ablation vs. naive baseline
- **Week 3:** FastAPI + Streamlit UI, Dockerized, deployed; monitoring dashboard
- **Week 4:** tests, README/case-study writeup, demo polish

## Status

🚧 Week 2 — hybrid retrieval (BM25 + dense + reciprocal rank fusion + cross-encoder rerank)
is built and benchmarked against the Week 1 dense-only baseline (`src/eval/retrieval_eval.py`,
no LLM needed — see case_study.md for numbers). RAGAS harness (`src/eval/ragas_eval.py`) is
written but untested. Generation (LLM answer step) is implemented but also untested — both
need `ANTHROPIC_API_KEY`, which no environment has had access to yet.

Verified: `python -m src.try_retrieval` and `python -m src.eval.retrieval_eval` confirm
retrieval behaves as designed (see case_study.md for the full numbers) — most notably, dense
retrieval alone gets the current-vs-stale doc right only 11% of the time (worse than chance),
and reranking is what actually fixes it (77.8%). 9 unit tests pass (`pytest tests/`). Docker
image builds clean and `/health` responds `200 {"status":"ok"}` from a real container run.
