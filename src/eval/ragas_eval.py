"""RAGAS-based generation-quality evaluation.

UNTESTED — written against the ragas 0.4.3 / langchain-core 1.x API surface
pinned in requirements.txt, but never actually run, because no
ANTHROPIC_API_KEY has been available on this machine yet. Both the answer
generation (src/generate.py) and the RAGAS judge LLM need one. Expect to
have to debug the exact ragas call signature the first time this runs —
that library's API has moved around across versions.

Uses Claude (via langchain-anthropic) as the RAGAS judge LLM, for
consistency with the rest of the pipeline, rather than RAGAS's OpenAI
default. Requires `pip install langchain-anthropic` (added to
requirements.txt but not yet installed in this project's venv).

This is deliberately separate from src/eval/retrieval_eval.py, which checks
retrieval quality without needing any LLM at all.

Run (once ANTHROPIC_API_KEY is set):
    python -m src.eval.ragas_eval
"""

from __future__ import annotations

import json
from pathlib import Path

from datasets import Dataset
from langchain_anthropic import ChatAnthropic
from ragas import evaluate
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness

from src.pipeline import get_retriever
from src.generate import answer_question

ROOT = Path(__file__).resolve().parents[2]
QUESTIONS_PATH = ROOT / "data" / "raw" / "questions.jsonl"


def build_ragas_dataset(sample_size: int | None = 20) -> Dataset:
    with QUESTIONS_PATH.open(encoding="utf-8") as f:
        questions = [json.loads(line) for line in f]
    # Skip unanswerable questions - there is no reference context/answer to
    # score faithfulness or context recall against.
    answerable = [q for q in questions if q["category"] != "unanswerable"]
    if sample_size:
        answerable = answerable[:sample_size]

    retriever = get_retriever()
    rows = {"question": [], "contexts": [], "answer": [], "ground_truth": []}

    for q in answerable:
        hits = retriever.query(q["question"], top_k=5)
        contexts = [h["text"] for h in hits]
        generated_answer = answer_question(q["question"], hits)

        rows["question"].append(q["question"])
        rows["contexts"].append(contexts)
        rows["answer"].append(generated_answer)
        # notes field doubles as a rough ground-truth summary for context_recall;
        # not a substitute for a hand-written reference answer.
        rows["ground_truth"].append(q["notes"])

    return Dataset.from_dict(rows)


def run(sample_size: int | None = 20) -> None:
    dataset = build_ragas_dataset(sample_size=sample_size)
    judge = LangchainLLMWrapper(ChatAnthropic(model="claude-sonnet-4-5"))

    result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        llm=judge,
    )
    print(result)
    result.to_pandas().to_csv(ROOT / "data" / "raw" / "ragas_report.csv", index=False)
    print(f"Wrote per-question scores to {ROOT / 'data' / 'raw' / 'ragas_report.csv'}")


if __name__ == "__main__":
    run()
