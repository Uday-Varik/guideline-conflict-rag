FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY data/scripts/ data/scripts/
COPY src/ src/
COPY api/ api/

# Corpus generation is deterministic (seeded) — baking it into the image at
# build time keeps the container self-contained, with no runtime generation
# step or external volume needed.
RUN python data/scripts/generate_corpus.py && \
    python data/scripts/generate_questions.py && \
    python -m src.build_index

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
