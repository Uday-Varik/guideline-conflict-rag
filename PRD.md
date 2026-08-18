# PRD: Lending Guideline Conflict-Resolution Assistant

**Repo:** `guideline-conflict-rag` | **Owner:** Uday Varikuppala | **Status:** Draft | **Last updated:** 2026-08-18

## 1. Summary

A retrieval-augmented generation (RAG) system that lets loan underwriters and servicing staff
ask natural-language questions against a corpus of lending guidelines, investor overlays, and
compliance bulletins, and get a cited answer — with explicit surfacing of cases where sources
disagree, instead of a confident single answer that silently picks a side.

## 2. Problem statement

Underwriters reconcile guidance from multiple investors whose overlays change frequently and
often conflict, plus compliance bulletins that supersede older guidance. Manual lookup is slow
and error-prone; a naive RAG system is worse, because it can confidently answer from a stale or
minority-investor source without flagging that other sources disagree.

## 3. Goals

- G1: Answer underwriting questions with source-cited, retrieval-grounded responses.
- G2: Detect and surface conflicting guidance across sources rather than silently resolving it.
- G3: Make answer quality measurable and regression-testable (not eyeballed once and shipped).
- G4: Ship as a deployed, interactive demo a reviewer can query directly.

## 4. Non-goals

- Not a real compliance/legal decision system — outputs are informational, not authoritative.
- Not fine-tuning an LLM — the project is about retrieval/eval architecture, not model training.
- Not handling real investor/borrower data — synthetic corpus only, no confidential data.
- Not optimizing for scale beyond a demo-sized corpus (~150-300 docs).

## 5. Primary persona

**Dana, mortgage underwriter.** Needs to quickly confirm eligibility rules (DTI thresholds,
documentation requirements, hardship-forbearance criteria) across multiple investor overlays
without manually cross-referencing a dozen PDFs, and needs to know when investors disagree so
she escalates instead of guessing.

## 6. Functional requirements

| ID | Requirement |
|---|---|
| FR1 | Ingest a synthetic corpus of lending guidelines/overlays/bulletins with metadata (investor, version, effective date). |
| FR2 | Accept a natural-language question via API. |
| FR3 | Retrieve candidate passages using hybrid search (BM25 + dense embeddings, reciprocal rank fusion). |
| FR4 | Rerank candidates with a cross-encoder before generation. |
| FR5 | Generate an answer citing specific source document(s) and section(s). |
| FR6 | Detect when top retrieved sources conflict (different investors, or a bulletin supersedes another) and surface this explicitly in the response instead of picking one silently. |
| FR7 | Run an automated RAGAS evaluation suite (faithfulness, answer relevance, context precision/recall) against a fixed question set on demand. |
| FR8 | Expose a monitoring view showing eval metrics over time and flagging degradation. |
| FR9 | Expose `/query`, `/health`, `/metrics` API endpoints; provide a UI for interactive querying. |

## 7. Non-functional requirements

- **Cost:** $0 — free-tier compute/hosting and pay-per-token LLM API only.
- **Latency:** target end-to-end query response under ~5s for the demo (not optimized for
  production SLAs; documented as a known limitation).
- **Reproducibility:** the eval suite runs as a single command and produces a consistent report.
- **Deployability:** Dockerized; runs on Hugging Face Spaces or Render free tier.

## 8. Success metrics

- RAGAS scores (faithfulness, relevance, context precision/recall) measurably improve from a
  naive dense-only baseline to the hybrid+rerank pipeline — reported honestly either way.
- Conflict-detection recall on a held-out set of questions specifically designed to have
  conflicting sources (target: majority caught, exact bar set after baseline is measured).
- Deployed demo + completed `case_study.md` by end of Week 4.

## 9. Milestones

| Week | Deliverable |
|---|---|
| 1 | Synthetic corpus + question set generated; naive dense-only RAG running end-to-end |
| 2 | Hybrid retrieval + reranking + RAGAS harness; ablation vs. naive baseline |
| 3 | FastAPI + Streamlit UI, Dockerized, deployed; monitoring dashboard |
| 4 | Tests, README/case-study writeup, demo polish |

## 10. Risks & assumptions

- **Risk:** synthetic corpus may not capture the full messiness of real investor overlays.
  *Mitigation:* deliberately inject version conflicts, stale bulletins, and near-duplicate
  guidance during generation (see `data/scripts/`).
- **Risk:** reranking adds latency. *Mitigation:* measure and report the tradeoff explicitly
  rather than hiding it.
- **Assumption:** LLM API usage stays within free/low-cost tier at demo question volumes.

## 11. Open questions

- Exact conflict-detection threshold/recall target — set after Week 1 baseline numbers exist.
- Final hosting choice (HF Spaces vs. Render) — decide in Week 3 based on cold-start latency.
