# Case Study: Lending Compliance & Underwriting Assistant

> Filled in progressively as the project develops. Structure mirrors what hiring managers
> actually ask about, so this doubles as interview prep.

## 1. Business problem

Mortgage underwriters and servicing staff have to reconcile guidance from multiple investors,
each with its own overlay on top of agency minimums — DTI caps, LTV limits, documentation
requirements — and those overlays change on their own schedule, so an underwriter working from
memory or an outdated PDF can confidently apply a rule that's no longer current. The failure
mode isn't "no answer" — it's a *wrong but confident* answer, either because it silently picks
one investor's rule when the real answer is "it depends," or because it cites a superseded
bulletin as if it were current. This project answers: **"Tell me about a RAG system you've
deployed in production"** and **"How do you think about model monitoring and evaluation?"**

## 2. Why this project

This is a deliberate extension of real work — a BERT-classifier + basic LangChain RAG system
built at FedEx for complaint routing — into the area where that work was thinnest: retrieval
depth and evaluation rigor. The fintech framing (lending guidelines, investor overlays) draws
on real Caliber Home Loans experience (prepayment risk, delinquency, regulatory reporting)
rather than a cold-start domain. It directly targets the highest-leverage gap for 2026
hiring — LLM/RAG shows up in the large majority of the postings being targeted, and "basic
RAG" is now table stakes; hybrid retrieval, reranking, and an honest evaluation methodology are
what separate a tutorial clone from someone who has actually shipped one and knows where it
breaks.

## 3. Technical approach & key decisions

- **Deterministic synthetic data over LLM-generated data.** The corpus and question set are
  produced by seeded Python generators (`data/scripts/`), not an LLM. This means every planted
  conflict and every planted stale document has *exact* ground truth, so retrieval quality can
  be measured against a known answer instead of having to manually audit whatever an LLM
  happened to produce.
- **Dense-only baseline first, hybrid second.** Week 1 shipped a working (if unremarkable)
  dense-retrieval pipeline before any optimization, specifically so the Week 2 hybrid+rerank
  additions could be measured as a real ablation against a working baseline, not just assumed
  to be better.
- **Retrieval evaluation before generation evaluation.** RAGAS (`src/eval/ragas_eval.py`)
  measures generation quality but needs an LLM to run. `src/eval/retrieval_eval.py` measures
  retrieval quality using the question set's `expected_doc_ids` as ground truth and needs no
  LLM at all — which meant real, quantified retrieval findings were available well before an
  API key was, instead of the whole evaluation story being blocked on external access.
- **The result that actually drove a design decision:** the retrieval ablation showed dense
  retrieval alone identifies the *current* (non-superseded) version of a policy only 11% of the
  time — worse than chance — and naively fusing in BM25 doesn't help (7.4%), because neither
  method has any notion of document recency, only topical similarity. Reranking is what fixes
  it (77.8%). That's not a hypothetical justification for adding a reranker — it's a measured
  finding that the earlier stages of the pipeline were confidently wrong most of the time on
  exactly the failure mode this project is about.
- **Lean runtime vs. dev dependencies.** `requirements.txt` (deployed) intentionally excludes
  `ragas`/`langchain`/`datasets` — evaluation-only dependencies that would otherwise pull ~1.5GB
  into a free-tier container for no runtime benefit. `requirements-dev.txt` carries the full set
  for local development and eval.

## 4. Research inspiration & adaptation

Loosely inspired by hybrid-retrieval literature (BM25 + dense fusion via reciprocal rank
fusion, the approach behind several production search systems' hybrid modes) and the RAGAS
evaluation framework. The adaptation: rather than a generic open-domain QA benchmark, the
retrieval corpus and question set are built around a specific operational failure mode —
investor-guideline conflicts and silently-superseded bulletins — and the evaluation asks a
narrower, more diagnostic question than RAGAS alone would: not just "is the retrieved context
relevant," but specifically "does retrieval prefer the current version of a document over its
near-identical stale predecessor." That's the rank-1 metric in `src/eval/retrieval_eval.py`,
which doesn't come from RAGAS or the source literature — it was added after a manual spot check
showed dense and stale-doc distances were nearly tied, which the standard hit@k metric hid
entirely.

## 5. What makes this not a tutorial clone

- The corpus isn't scraped or LLM-generated text laundered into "synthetic" — it's a fully
  parameterized domain model (`data/scripts/domain.py`) where every conflict, every stale
  document, and every deliberately-missing investor/topic pair is a specific, traceable design
  choice with known ground truth, not an artifact of whatever a generation prompt produced.
- The headline finding (rank-1 accuracy of 11% for dense retrieval on the staleness task) is a
  measured result, not an assumption — and it's reported honestly including the part that's
  *bad news for the baseline*, along with the finding that BM25 fusion alone doesn't fix it
  either. A tutorial writeup reports the happy path; this reports what broke and specifically
  which technique fixed it.
- Evaluation is split into what can be measured without an LLM (retrieval quality, fully
  quantified) and what requires one (generation quality, via RAGAS) — rather than treating "the
  demo produced a plausible-looking answer" as the evaluation.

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

**New:** hybrid retrieval design (BM25 + dense fusion via reciprocal rank fusion), cross-encoder
reranking, retrieval-quality evaluation methodology independent of generation, vector database
usage (Chroma) beyond a toy example.

**Deepened:** LangChain/RAG (from a surface-level classifier-plus-RAG system to a
production-shaped pipeline with a measured ablation), synthetic data engineering (parameterized,
seeded generation with planted ground-truth failure cases rather than one-off fake data),
containerized deployment discipline (separating runtime from dev dependencies, baking
deterministic build steps into the image rather than relying on runtime setup).

**Not yet demonstrated in this repo (blocked on API access):** LLM-as-judge evaluation (RAGAS),
prompt-based citation/conflict-flagging behavior, end-to-end generation quality.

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

**Top 3 likely questions:**
1. *"How do you evaluate RAG quality without ground truth?"* — Two layers: retrieval quality is
   measured against known `expected_doc_ids` planted in the synthetic question set (no LLM
   needed); generation quality uses RAGAS (faithfulness, relevance, context precision/recall)
   as an LLM-judged layer on top. Keeping them separate meant the retrieval story was fully
   quantified before generation evaluation was even runnable.
2. *"Why hybrid retrieval over pure dense embeddings?"* — Coverage on ambiguous queries: for
   questions that don't specify an investor, hybrid+rerank retrieves 59% of the relevant
   cross-investor documents in top-5 vs. 51% for dense-only. The bigger reason, though, is the
   staleness result below — dense alone is actively unreliable at a task that matters more than
   raw relevance.
3. *"What's the hardest bug/finding in this project?"* — Dense retrieval identifies the current
   (non-superseded) version of a policy correctly only 11% of the time — worse than chance —
   and adding BM25 fusion doesn't fix it (7.4%), because neither method has any signal about
   document recency. Only reranking recovers it, to 77.8%. That was a genuine surprise, not a
   result chosen to fit a narrative.

**2-minute pitch:** *"Underwriters have to reconcile lending guidelines across investors whose
overlays conflict and go stale on their own schedules. I built a RAG assistant with hybrid
retrieval and reranking to answer underwriting questions with cited sources, and flag when
guidance actually conflicts instead of confidently picking one investor's answer. The
interesting part was the evaluation: I found dense retrieval alone gets the current-vs-stale
document right only 11% of the time on this corpus — worse than chance — and naively adding
keyword search doesn't help. Reranking is what actually solves it, jumping to 78%. That taught
me hybrid fusion and reranking aren't interchangeable 'more retrieval tricks' upgrades — they
solve different failure modes, and I wouldn't have known which one mattered here without
building a retrieval-only evaluation that didn't depend on having an LLM available yet."*

**"How did you adapt the research?"** — *"RAGAS and hybrid-retrieval literature are typically
evaluated on generic open-domain QA. I adapted both to a narrower, more diagnostic question:
not just whether retrieved context is relevant, but specifically whether retrieval prefers the
current version of a document over its near-identical stale predecessor — a rank-1 metric that
isn't part of standard RAGAS or the fusion literature, added after a manual spot check showed
current and stale documents sitting at nearly identical embedding distance."*

**A fair criticism, and the honest response:** *"This corpus is synthetic — does it reflect real
investor-guideline messiness?"* Partially, by design: version conflicts, stale bulletins, and
deliberately-missing investor/topic combinations are planted explicitly rather than left to
chance, which is good for controlled evaluation but means the corpus is cleaner and more
structured than a real compliance KB (inconsistent formatting, scanned PDFs, contradictions
within a single document) would be. What I'd instrument first against real traffic: log actual
underwriter questions and use them to expand the eval set past the four planned categories,
since real ambiguity rarely sorts as neatly as "factual / superseded / conflict /
unanswerable."
