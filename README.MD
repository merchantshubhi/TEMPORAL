# Temporal KG Memory Service

A FastAPI service that gives LLM agents a **time-aware, evidence-linked memory**. It extracts time-stamped facts from text, stores them in a knowledge graph without ever overwriting, answers questions "as of" a given date, and is tested under conflicting concurrent writes.

> **Status:** early development (Day 1 of a 14-day plan complete). No benchmark results yet; the Results section will be filled with measured numbers only.

## Problem

LLM agents forget everything outside their context window, and facts about the world change. A flat vector store returns old and new facts side by side with no sense of which is current. When several agents write to the same memory, conflicting facts can be lost or corrupted.

## Approach

1. **Extract** facts as `(subject, relation, object)` triples with absolute dates from incoming text.
2. **Store append-only.** A newer fact closes the older one's validity interval (`valid_to`) instead of deleting it.
3. **Link every fact to its evidence**, a verbatim `Passage`, so answers can quote their source.
4. **Retrieve through two channels:** time-filtered graph facts and dense search over passages. The passage channel can be switched off to measure its contribution.
5. **Resolve conflicts at query time** using one of several configurable strategies, then compare them under concurrent writes.

## Inspirations

This is a systems project **inspired by** the papers below. It does not reproduce their methods or results.

| Source | Idea borrowed (simplified) |
|---|---|
| **RoMem**, arXiv 2604.11544 (EMNLP 2026) | Append-only storage where contradicting facts coexist; conflicts resolved at query time; static vs dynamic relations (here a hand-written map instead of a learned one) |
| **MemWeaver**, arXiv 2601.18204 | Knowledge graph with normalized absolute-time metadata; a verbatim passage layer as evidence; evidence traceability |
| **Always-On Agents** survey, arXiv 2606.30306 | Motivation for the concurrency experiment: graph memory is often built offline, and few works handle versioning or integrity under concurrent agent writes |

Not implemented: RoMem's continuous phase-rotation time modelling and MemWeaver's experience-memory layer.

## Architecture

```
Agent / user
     |
     v
FastAPI service
  |- POST /episodes   text -> Passage + extracted Facts
  |- POST /query      question (+ as_of) -> answer, facts, quoted passages
  |- GET  /entity/{name}   debug view of an entity's facts
     |
     +--> Extractor (LLM, schema-validated)
     +--> Retrieval: graph channel (time filter) + passage channel (embeddings)
     |
     v
Store interface
  |- NetworkX backend (prototype, tests)
  |- Neo4j backend (concurrency experiments)
```

**Data model** (`app/schemas.py`)

- `Passage`: `id`, `text`, `timestamp`, `speaker`
- `Fact`: `subject`, `relation`, `object`, `valid_from`, `valid_to` (`None` = still true), `recorded_at`, `passage_id`, `confidence` (optional, treated as an experiment)

## Tech stack

| Layer | Choice |
|---|---|
| API | FastAPI, Pydantic v2, pydantic-settings, Uvicorn |
| Graph store | NetworkX (prototype), Neo4j (Day 8) |
| Embeddings | Small local sentence-embedding model (planned) |
| LLM | Any function-calling LLM for extraction and answering (planned) |
| Testing | pytest, FastAPI TestClient, httpx |
| Packaging | Docker / docker-compose (planned) |

## Project structure

```
app/
  main.py        app wiring, lifespan, /health
  schemas.py     Fact, Passage and API models
  config.py      environment-based settings
  routers/       episodes, query, entities (stubs for now)
tests/           schema and API tests
```

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload     # http://localhost:8000/docs
pytest
```

## Milestones

| Days | Milestone | Status |
|---|---|---|
| 1 | Repo, FastAPI skeleton, Fact and Passage schemas, tests | Done |
| 2 | Temporal graph store (NetworkX) with unit tests | Planned |
| 3 | LLM fact extractor and passage storage | Planned |
| 4 | `/episodes`, `/query`, `/entity` endpoints | Planned |
| 5 | Two-channel retrieval and grounded answering | Planned |
| 6-7 | Agent tool integration, v0.1 cleanup | Planned |
| 8 | Neo4j backend | Planned |
| 9 | Evaluation sets (temporal questions, conflict cases) | Planned |
| 10-11 | Conflict strategies and concurrent-write experiment | Planned |
| 12 | Measurements: accuracy, latency, graph-only vs graph + passages | Planned |
| 13-14 | Documentation, Docker setup, final verification | Planned |

## Results

*To be added after Day 12, with the exact commands that regenerate each number.*

## Future work

- MemWeaver-style experience memory (distilled preferences and recurring patterns)
- Learned static vs dynamic relation detection and continuous time modelling, as in RoMem
- MCP server exposing remember/recall tools
- Entity linking against an external knowledge base such as Wikidata
- Calibrated confidence scores and a human review queue for low-confidence facts
- Edge deletion, node versioning and graph-integrity checks under heavy concurrent writes