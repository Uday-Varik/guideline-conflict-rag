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

**Retrieval ablation** (`src/eval/retrieval_eval.py`, no LLM required — measures whether the
expected source doc(s) appear in top-5, using ground truth from the question set):

| category | n | dense | hybrid | +rerank |
|---|---|---|---|---|
| factual | 29 | 1.000 | 1.000 | 1.000 |
| superseded | 27 | 1.000 | 1.000 | 1.000 |
| conflict | 12 | 0.506 | 0.547 | 0.592 |

**Superseded rank-1 accuracy** (does the #1 hit land on the CURRENT doc, not the stale one?
— the metric that actually matters for staleness, since hit@5 above is saturated: n=27):

| method | rank-1 accuracy |
|---|---|
| dense | 0.111 |
| hybrid (no rerank) | 0.074 |
| hybrid + rerank | 0.778 |

Unanswerable questions: avg top-1 dense distance 0.472, vs. 0.21-0.35 for genuine matches —
clear separation, a usable confidence signal.

Two honest findings worth calling out:

1. **Factual/superseded hit@5 is saturated** — with only ~2 candidate docs per investor/topic,
   top-5 almost always contains the right one regardless of method, so that comparison isn't
   discriminating for those categories.
2. **The rank-1 result is the most interesting number in the project.** Dense retrieval alone
   gets the current-vs-stale doc right only 11% of the time — *worse than chance* on a
   binary-ish choice — and naively fusing in BM25 makes it slightly worse still (7.4%), because
   BM25 has no more notion of "current" than dense embeddings do; both just match on topical
   similarity, which is nearly identical between a doc and its superseded predecessor.
   Reranking is what actually solves it, jumping to 77.8%. This means hybrid fusion and
   reranking are not interchangeable "add more retrieval tricks" upgrades — they solve
   different problems, and skipping reranking here would have shipped a system confidently
   wrong about which policy version is current most of the time.

**RAGAS scores (faithfulness, relevance, context precision/recall):** not yet run — blocked on
`ANTHROPIC_API_KEY`, which no environment has had access to so far. `src/eval/ragas_eval.py`
is written but untested.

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
