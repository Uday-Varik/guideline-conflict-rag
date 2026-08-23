# Case Study: Lending Compliance & Underwriting Assistant

> Filled in progressively as the project develops. Structure mirrors what hiring managers
> actually ask about, so this doubles as interview prep.

## 1. Business problem
_TODO_

## 2. Why this project
_TODO_

## 3. Technical approach & key decisions
_TODO — include the hybrid-retrieval-vs-dense-only ablation results once available_

## 4. Research inspiration & adaptation
_TODO — hybrid retrieval (BM25+dense fusion) and RAGAS; document what was adapted vs. reused_

## 5. What makes this not a tutorial clone
_TODO_

## 6. Results
_TODO — RAGAS scores (faithfulness, relevance, context precision/recall), before/after
hybrid+rerank, latency numbers_

## 7. Skills demonstrated
_TODO_

## 8. Data strategy

Fully synthetic, deterministically generated (`data/scripts/domain.py` + `generate_corpus.py`
+ `generate_questions.py`, seeded) rather than LLM-generated — chosen so every conflict and
stale document planted in the corpus has known, exact ground truth for evaluation, instead of
having to manually verify what an LLM happened to produce.

- **Corpus:** 142 documents — 101 investor-guideline docs (5 fictional investors + an
  "Agency Baseline" reference, across 12 topics: DTI/LTV/credit-score/reserves thresholds plus
  categorical policies like self-employed documentation and gift-funds requirements) + 41
  firm-wide bulletin documents used purely as retrieval noise/distractors.
- **Planted staleness:** 33 of the guideline docs are an old version superseded by a newer one
  (~45% of investor/topic pairs), simulating a real KB where outdated bulletins aren't deleted.
- **Planted gaps:** 4 investor/topic combinations are deliberately never generated, to produce
  genuine "not in the KB" ground truth rather than a faked gap.
- **Question set:** 77 questions across four categories — factual (29), superseded (27),
  conflict/no-investor-specified (12), unanswerable (9, including 5 fully out-of-domain
  questions with no relation to the corpus at all).
- **Investor names, values, and bulletin text are entirely fictional** — not derived from any
  real investor's actual published guidelines.

## 9. Deployment
_TODO — live demo link once deployed_

## 10. Interview talking points
_TODO — top 3 likely questions, 2-minute pitch, "how did you adapt the research" answer,
a fair criticism and how you'd respond_
