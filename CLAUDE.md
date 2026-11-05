# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Doppia is an open music analysis repository: a curated corpus of musical scores (MEI format) annotated with fragments, linked to a semantically rich knowledge graph in Neo4j. Phase 1 (notation infrastructure, knowledge graph, editorial tagging tools) is complete. **Phase 2** (public read path, glossary, user infrastructure, then collections, exercises and blog) is in progress, with **Track E (editorial acceleration)** inserted before Component 13. See `docs/roadmap/phase-2.md` and `docs/roadmap/track-e-editorial-acceleration.md`.

## Commands

### Start infrastructure (hybrid dev — recommended)
```bash
docker compose up   # neo4j, postgres, redis, minio only
```

Then in separate terminals:
```bash
# API
cd backend && source .venv/bin/activate && uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# Frontend
cd frontend && npm run dev
```

### Start full stack in Docker (CI / staging preview)
```bash
docker compose --profile app up
```

### Backend setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt   # local dev (includes all prod deps)
# pip install -r requirements.txt     # production / Docker only
```

### Knowledge graph seeding and validation
```bash
python scripts/seed.py --domain cadences           # seed a domain YAML into Neo4j
python scripts/validate_graph.py                   # run 10 structural checks against live Neo4j
python scripts/visualize_domain.py --domain <name> # export pyvis HTML for a seeded domain
python scripts/visualize_domain.py --domain <name> --output /tmp/<name>.html
```

**After every YAML change**, run `python scripts/visualize_domain.py --domain <name>` and visually confirm the structure before committing.

### Frontend
```bash
cd frontend
npm install
npm run dev         # outside Docker
npm run format      # Prettier — the committed tree is NOT Prettier-clean; format only the files you touched, never tree-wide
npm run lint        # ESLint (CI runs this)
npm run lint:css    # stylelint (CI runs this)
npm test            # Vitest unit tests (ghost geometry, state model, UI components)
```

### Python formatting and linting
```bash
black backend/
isort backend/
ruff check backend/
pip-audit -r backend/requirements.txt --no-deps   # dependency advisories (also report-only in CI)
```

### Tests
```bash
# From the repository root (testpaths is backend/tests, so bare pytest works anywhere):
pytest                                          # unit tests only (no Docker required)
pytest backend/tests/unit/                      # same as above, explicit path
DOPPIA_RUN_INTEGRATION=1 pytest backend/tests/integration/  # requires docker compose up
DOPPIA_RUN_INTEGRATION=1 pytest backend/tests/graph/        # requires seeded Neo4j
pytest --cov=backend --cov-report=term-missing  # with coverage (unit tests only)
```

Integration tests are skipped by default unless `DOPPIA_RUN_INTEGRATION=1` is set.
Integration tests must not assume an empty database — the local DB carries real
campaign data. Assertions on shared listing surfaces (review queue, browse by
concept) walk the full cursor pagination and scope to the ids the test inserted.
Snapshot tests (`tests/snapshots/`) are deferred to Phase 2 (Verovio regression guards).
Graph structure tests use `python scripts/validate_graph.py` directly (see below).

## Architecture

### Data flow
```
MEI Corpus → Verovio Tagging Interface → Fragment DB (PostgreSQL)
                                              ↕ concept tags
                                         Knowledge Graph (Neo4j)
```

The service layer in `backend/services/` owns all cross-database joins. No route handler touches a database directly. No repository crosses the PostgreSQL/Neo4j boundary.

### Database roles
- **Neo4j** — knowledge graph: concept nodes, typed relationships, PropertySchema/PropertyValue nodes. Used for multi-hop traversal (schema inheritance, prerequisite chains, exercise distractor queries).
- **PostgreSQL** — fragment database + user infrastructure. Stores MEI pointers, structured `summary` JSONB, `fragment_concept_tag` (the join surface to Neo4j), and all user/collection/exercise tables.
- **pgvector** (in PostgreSQL) — prose embedding layer; activated in Phase 3.
- **Redis** — caching and sessions; not required in Phase 1.

### Neo4j driver usage rule
- `neo4j` driver (raw Cypher) → all traversal queries → `backend/graph/queries/`
- `neomodel` ORM → routine CRUD on concept/schema nodes → `backend/graph/neomodel/`
- Never use neomodel for multi-hop traversal.

### Backend layers
- `backend/api/` — thin route handlers; no business logic; all routes prefixed `/api/v1/`
- `backend/services/` — business logic; owns cross-database joins
- `backend/models/` — Pydantic models and SQLAlchemy ORM
- `backend/graph/queries/` — named raw Cypher functions with typed parameters/returns
- `backend/graph/neomodel/` — neomodel class definitions
- `backend/seed/` — YAML seed files (seeded via `scripts/seed.py`)

### Frontend
React 18 + TypeScript + Vite + React Router v6. All `.js` files are forbidden in the source tree.

**Verovio SVG overlay rule:** Never modify Verovio's SVG output directly. All overlays (selection brackets, playback indicators) are absolutely-positioned HTML elements layered above the SVG container with `pointer-events: none`. Verovio re-renders can discard SVG changes at any time.

**MIDI playback:** Use `getElementsAtTime()` for mapping MIDI ticks to SVG elements — do not compute note positions from SVG geometry independently.

## Key Conventions

### Invariants (never violate)
- **Concept `id` values are immutable** once seeded — they are the join key between PostgreSQL `fragment_concept_tag.concept_id` and Neo4j `Concept.id`. Rename by changing `name`, never `id`.
- **`summary` JSONB is versioned** — increment `version` and write a migration script before any field name/type/structure change. See `docs/architecture/fragment-schema.md`.
- **`require_role()` and `require_owner_or_role()` are the only permitted permission mechanisms** — no inline role or ownership checks anywhere else. `require_role(*roles)` is any-of over the caller's role set (a route dependency); `require_owner_or_role()` lives in `backend/services/permissions.py` because it needs the loaded resource. Roles come from the `user_role` table, never from a JWT claim (ADR-037).
- **Pydantic validates before every database write** — no payload reaches any database without passing through a Pydantic model.
- **Seed scripts use `MERGE`, never `CREATE`** — bare `CREATE` in a seed script is a bug.
- **Machines propose; only human actions produce approved data** (ADR-041). Machine output enters the editorial workflow only as a candidate (kept outside the `fragment` table; machines never create `fragment` rows), a visibly preselected form value, or a review-queue flag that writes nothing. Any tool that preselects a value must record it in `fragment.value_provenance`.
- **MEI files are stored by S3 object key** (e.g. `mozart-piano-sonatas/k331/movement-1.mei`), never absolute path or URL. Signed URLs are resolved at request time.

### Python
- All function signatures must have complete type hints; use `from __future__ import annotations`.
- Route handlers are always `async def`; service functions that touch any DB are `async def`; pure computation is `def`.
- Google-style docstrings on all public functions, classes, and modules.
- Relationship type strings are constants in `backend/graph/queries/relationships.py` — no magic strings in application code.
- Record `music21.__version__` in `summary.music21_version` for every music21-derived field stored in `summary` JSONB.

### API
- All list endpoints use cursor-based pagination — no offset pagination.
- Error responses always use the envelope: `{"error": {"code": "SCREAMING_SNAKE", "message": "...", "detail": {}}}`. Codes defined as enums in `backend/models/errors.py`.

### Frontend design system
Before writing any UI code, read `docs/mockups/opus_urtext/DESIGN.md`. Key constraints: Henle Blue `#3f5f77`, Urtext Cream `#fbf9f0`, Newsreader for display/body, Public Sans for labels, **0px border-radius everywhere**, no 1px solid dividers, depth through tonal layering only. Deviating without a documented reason is treated as a style violation.

### Commits
Conventional Commits with a project-specific `seed:` type for knowledge graph YAML changes:
- `feat:`, `fix:`, `seed:`, `test:`, `docs:`, `chore:`, `refactor:`, `perf:`
- `seed:` commits must include the domain in scope: `seed(cadences):`, `seed(sequences):`, etc.
- **Do not commit without explicit human approval**, unless the change is a truly trivial fix (typo, import sort, whitespace). For any substantive code or doc change, stop and wait for the human to review before committing.

### Branching
- **Never commit directly to `main`** — all work (code and docs alike) goes on a `feature/` or `fix/` branch and merges via pull request. If asked to commit while on `main`, create a branch first.
- `main` is always deployable to staging and must pass CI (tests + linting + graph validation).
- Feature branches: `feature/{short-description}`; fix branches: `fix/{short-description}`.

## Definition of Done

Before finishing any implementation task:
1. Check whether any file in `docs/architecture/` or `docs/adr/` describes the area you changed — if so, update it in the same commit.
2. Don't introduce any design decision that isn't already captured in an ADR without checking with me first. If accepted, note it either a new `docs/adr/` file or an addition to an existing one.
3. Always verify an implementation against the invariants listed above.
4. Run `black backend/ && isort backend/ && ruff check backend/` and fix any errors before committing.

## Important Documentation
| Document | Purpose |
|---|---|
| `docs/architecture/knowledge-graph-design-reference.md` | Three-layer graph design, modelling decision rules, Cypher examples |
| `docs/architecture/edge-vocabulary-reference.md` | Authoritative edge type vocabulary — check before adding new edges |
| `docs/architecture/fragment-schema.md` | `summary` JSONB field-by-field spec and versioning policy |
| `docs/architecture/knowledge-graph-domain-map.md` | Confirmed domains, areas under exploration, and explicitly excluded scope |
| `docs/architecture/error-handling.md` | Exception hierarchy, error propagation, cross-database failure cases |
| `docs/architecture/security-model.md` | CORS policy, rate limiting, signed URL lifecycle, dev auth bypass |
| `docs/mockups/opus_urtext/DESIGN.md` | Authoritative design system for all frontend work |
| `docs/adr/` | Architecture Decision Records for all non-obvious decisions |
| `docs/roadmap/phase-2.md` | Phase 2 component order, Track M, and the decisions log |
| `docs/roadmap/track-e-editorial-acceleration.md` | Track E stages (E0–E6), decisions taken and deferred; governed by ADR-041 |
| `docs/howto/tagging-guidelines.md` | How to tag: fragment bounds, stages, function rulings, and the cases that need a rule |
| `docs/howto/prose-annotation-guidelines.md` | What fragment prose contains and the review checklist (P1–P8) applied to it |
| `docs/roadmap/phase-2-entry-backlog.md` | Everything Phase 1 deliberately left open — first input to Phase-2 planning |
| `docs/deployment.md` | Staging/production setup, deploy flow, re-ingestion protocol, free-tier operations |
| `CONTRIBUTING.md` | Full coding conventions, testing strategy, and branching policy |
