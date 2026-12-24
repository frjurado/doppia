# Fragment Schema Reference

## Status and purpose

This document is the authoritative specification for the fragment data model. It covers the PostgreSQL table definitions, the `summary` JSONB structure, the cross-database join pattern between PostgreSQL and Neo4j, and the versioning policy.

**The `summary` JSONB schema defined here is treated as a published API from the moment the first fragment record is written.** The Phase 3 AI reasoning layer will consume this structure directly via tool calls. Changing field names, removing fields, or restructuring the hierarchy after production fragments exist requires a versioned migration of every affected record. Additions of new optional fields at the top level are safe without a version bump, provided existing consumers ignore unknown fields. Everything else is a breaking change.

When any breaking change is made: increment `version`, write a migration script in `backend/data_migrations/`, update this document, and run the migration in staging before production. (Note: `backend/data_migrations/` contains JSONB data migrations for `fragment.summary`; Alembic schema migrations live separately in `backend/migrations/`.)

---

## PostgreSQL table definitions

### `fragment`

The central record. One row per tagged musical excerpt.

```sql
CREATE TABLE fragment (
    -- Identity
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- MEI source location (resolved via the movement row)
    movement_id         UUID NOT NULL REFERENCES movement(id) ON DELETE RESTRICT,
    bar_start           INTEGER NOT NULL,       -- inclusive; <measure @n> value (human coordinate)
    bar_end             INTEGER NOT NULL,       -- inclusive; <measure @n> value (human coordinate)
    mc_start            INTEGER NOT NULL,       -- 1-based document-order position index; maps directly to Verovio measureRange start operand
    mc_end              INTEGER NOT NULL,       -- 1-based document-order position index; maps directly to Verovio measureRange end operand

    -- Sub-measure precision
    beat_start          FLOAT,                  -- beats from start of bar_start measure
    beat_end            FLOAT,                  -- beats from start of bar_end measure

    -- Notated context (display-only; not needed for rendering since mc_start/mc_end already identify the physical measures unambiguously)
    repeat_context      TEXT,                   -- e.g. "first_ending"; null if unambiguous

    -- Structured analytical summary (see below for full specification)
    summary             JSONB NOT NULL,

    -- Prose annotation (raw text; embeddings generated in Phase 3)
    prose_annotation    TEXT,

    -- Per-fragment licence (ADR-009)
    data_licence        TEXT,

    -- Hierarchy: sub-parts link to their parent (arbitrary depth allowed)
    parent_fragment_id  UUID REFERENCES fragment(id) ON DELETE CASCADE,

    -- Peer review state machine (see fragment_review for per-reviewer records)
    status              TEXT NOT NULL DEFAULT 'draft'
                            CHECK (status IN ('draft', 'submitted', 'approved', 'rejected')),
    created_by          UUID REFERENCES app_user(id),

    -- Audit timestamps
    created_at          TIMESTAMPTZ DEFAULT now(),
    updated_at          TIMESTAMPTZ DEFAULT now()
);

-- GIN index for querying into the JSONB summary (e.g. filtering by concept or property value)
CREATE INDEX fragment_summary_gin ON fragment USING GIN (summary);

-- Index for sub-part lookups
CREATE INDEX fragment_parent_idx ON fragment (parent_fragment_id)
    WHERE parent_fragment_id IS NOT NULL;

-- Index for status-filtered browsing (the most common query pattern)
CREATE INDEX fragment_status_idx ON fragment (status);

-- Index for movement-scoped queries (all fragments in movement X)
CREATE INDEX fragment_movement_idx ON fragment (movement_id);
```

> **Planned (ADR-041, 2026-10-08).** Three provenance columns, `origin`, `origin_ref` and `value_provenance`, are added by the first Track E stage that writes them (E3 at the latest; see `docs/roadmap/track-e-editorial-acceleration.md`). They record how a fragment started and which values were machine-preselected and accepted unchanged. They are columns, not `summary` fields, because provenance is editorial metadata and not analysis. This table definition is updated when the migration lands.

**`movement_id`** is the foreign key to the `movement` row that owns the MEI source. The S3 object key is resolved by reading `movement.mei_object_key`; there is no `mei_file` column on the fragment itself, because the key belongs to the movement and the fragment inherits it. Keys follow the pattern `{composer.slug}/{corpus.slug}/{work.slug}/{movement.slug}.mei` (e.g. `mozart/piano-sonatas/k331/movement-1.mei`).

**`bar_start` / `bar_end`** are the `<measure @n>` values from the MEI source — the **human coordinate**. They are the numbers a musician sees on the score and are used for display labels ("m. 72–75"), API responses, and editorial communication. They are fragile as machine identifiers: they can be non-integer (`X1`, `X2` in MuseScore exports), repeat across volta endings (both endings share the same `@n`), and pickup bars use `@n="0"`. These columns are retained as-is for display; all rendering uses `mc_start`/`mc_end` instead. See `docs/adr/ADR-015-dual-measure-coordinate-system.md` for the full rationale and `docs/adr/ADR-005-sub-measure-precision.md` for the beat-precision implementation.

**`mc_start` / `mc_end`** are 1-based document-order position indices over `<measure>` elements in the MEI source — the **machine coordinate**. They are stable, always integer, unique within a movement, and map directly to Verovio's `measureRange` operands without any conversion (`mc_start` → range start, `mc_end` → range end). They are the same counter as DCML `mc`: both count measures in document order, so `mc=N` from a DCML harmonies TSV identifies the same physical measure as position index N for any movement whose annotation was derived from that MEI file. Both coordinates are written at tag time by the tagging tool, which has the MEI in memory. `repeat_context` is display-only and is no longer needed for rendering disambiguation since `mc_start`/`mc_end` already identify the physical measures unambiguously. See `docs/adr/ADR-015-dual-measure-coordinate-system.md`.

**`beat_start` / `beat_end`** define the selection boundary within their respective measures. Inclusion is *onset-based*: a note whose onset falls inside the `[beat_start, beat_end)` range is part of the fragment; a note whose onset falls outside is not, regardless of sounding duration. This creates a deliberate asymmetry at the start boundary — a note sounding at `beat_start` but attacked before it is excluded — and at the end boundary — a note attacked before `beat_end` but sustaining past it is included.

**Rendered extent vs. data boundary.** The beat-level fields govern *data inclusion* — which notes' analytical properties are part of the fragment's summary — but not *visual inclusion*. The rendered score always displays full measures `[bar_start, bar_end]` inclusive, because Verovio cannot render a partial bar without distorting the metre and because theorists need the surrounding metric context to read the excerpt. The UI may apply visual emphasis (bracket, shading, muted notes outside the boundary) to indicate the data range within the rendered bars, but it must never truncate a bar. A consequence at the end boundary: a note whose onset is within `[beat_start, beat_end)` but whose duration extends past `beat_end` is still part of the fragment's data; the renderer shows the note in full because the rest of the bar is shown in full anyway.

**`repeat_context`** is a display-only field that records which repeat ending a fragment falls in: `first_ending`, `second_ending`, or further values as they arise. Null means the fragment does not fall inside any ending. It is no longer used for rendering disambiguation — `mc_start`/`mc_end` already identify the physical measures unambiguously without it.

> **Updated 2026-07-26 (Component 11 Step 10 / M6).** The "cleaner long-term approach — filtering harmony events by `mc` range directly" that this paragraph deferred to Component 3 **has landed**, brought forward because it was not merely cleaner but necessary: on a movement whose bar numbers restart, the `mn` range matches both passes, and on K331/ii the MEI's `@n` and the DCML `mn` disagree outright (the MEI restarts at the Trio, the annotation numbers through), so a Trio fragment was served the *Menuetto's* harmony. `_slice_harmony_events`, `_sources_in_range`, and the `GET /analysis/events` endpoint now match on `mc_start <= mc <= mc_end` for any event carrying an `mc`; the `(mn, volta)` test, and with it `repeat_context`'s role in this query, remains only as the fallback for an event with no `mc` (manually inserted ones — `mc` is optional on the harmony API payloads). See ADR-015 and ADR-036.

**`section_label`** is not a stored column: it is resolved on read from the `movement_section` table by `mc` containment and returned on the fragment read models (`FragmentDetailResponse`, `FragmentListItem`, `ReviewQueueItem`, `ConceptBrowseItem`). It names the movement section a fragment begins in ("Trio") and is non-null only for movements whose notated bar numbers restart — K331/ii, where "mm. 12–15" would otherwise name two different places in the score. Resolution is server-side because `ConceptBrowseItem` (the public browse card and glossary example caption) carries no machine coordinate to resolve it from. Display convention, including the volta suffix rendered from `repeat_context`, is in [ADR-036](../adr/ADR-036-movement-sections-and-bar-label-disambiguation.md).

**`parent_fragment_id`** records sub-part nesting. The database imposes no depth limit: nesting may be arbitrarily deep when it is conceptually valid (a composite concept whose stages themselves have stages). The tagging UI performs visual flattening beyond two visible levels so the score does not become unreadable, but the data model preserves the true hierarchy. A sub-part's extent must fall within its parent's; this constraint is enforced by the service layer, not the database. The comparison is on **`(mc, beat)` position pairs**, not on bar numbers: `mc` is the only unambiguous measure coordinate (bar numbers repeat across sections and endings, so `bar_start` alone cannot order two positions in K331/ii), and within a measure the beats order the pair, with a null beat meaning that measure's own edge — which is why no meter is needed to compare them. *(Corrected 2026-07-27, Component 11 Step 11: the check was bar-only, and its stated reason for excluding beats — "beat values are measure-local" — only holds for beats stripped of their measure. That gap is how M7's whole-measure stage bounds were written under a fragment starting at beat 3.)*

**Stage sub-fragments.** Cadence stage data is stored as child fragments using this mechanism — not as a `stages` key inside the parent's `summary`. Every confirmed stage (required, or optional and not toggled absent) produces one child fragment: `concept_id` is the stage concept's id (`CadentialInitialTonic`, `CadentialPreDominant`, `CadentialDominant`, `CadentialFinalTonic`), spatial bounds match the stage bracket, and `summary.properties` carries whichever stage property values were recorded (`Stage1Components`, `Stage2Components`, `Cadential64` — all optional). A child fragment with an empty `summary.properties` object is valid; the fragment's existence asserts that the stage is present and where it falls.

**`status`** drives the peer review state machine: `draft → submitted → approved` (or `rejected → draft`). Only `approved` fragments are visible in the public fragment browser. The status filter is enforced at the service layer on every read — the single-record GET, the movement-scoped list, the review queue, and the concept-scoped browse — and cannot be bypassed by a direct API call. The decisions recorded by individual reviewers live in the `fragment_review` table (below); `status` on the fragment is the aggregate outcome.

---

### `fragment_concept_tag`

The join surface between PostgreSQL and Neo4j. One row per concept tagged on a fragment; a fragment can carry more than one concept tag (e.g. a PAC that is also identified as occupying a consequent phrase slot). This is a genuine many-to-many relation: one fragment can be tagged with multiple concepts, and one concept can be tagged on many fragments.

```sql
CREATE TABLE fragment_concept_tag (
    fragment_id  UUID REFERENCES fragment(id) ON DELETE CASCADE,
    concept_id   TEXT NOT NULL,          -- references Concept.id in Neo4j
    is_primary   BOOLEAN NOT NULL DEFAULT true,
    PRIMARY KEY (fragment_id, concept_id)
);

CREATE INDEX fct_concept_idx ON fragment_concept_tag (concept_id);
```

**`concept_id`** values are the `id` strings used as primary keys in the Neo4j graph (`REQUIRE c.id IS UNIQUE`). There is no database-level foreign key across systems; referential integrity is enforced by the Pydantic validation layer at write time. If a `concept_id` is not found in Neo4j during validation, the write is rejected.

**`is_primary`** distinguishes the concept that drove the tagging decision — the one the annotator was explicitly claiming about the passage — from contextual concepts applied for cross-referencing purposes. A fragment tagged as a PAC *because* it is a PAC carries `PerfectAuthenticCadence` as `is_primary = true`. The same fragment may also carry `ConsequentPhrase` as `is_primary = false` because the passage happens to occupy a consequent slot — useful for cross-referencing but not the analytical claim the fragment exists to record. Queries looking for "fragments of type PAC" should filter on `is_primary = true`; queries assembling all cross-references for a concept should not. By convention, the primary concept is also the first entry in the denormalised `summary.concepts` array.

**Role qualifiers do not live here.** Earlier drafts carried `structural_role` and `formal_context` columns on this table; they were dropped because they restate at the join-table level what the concept itself already asserts. If a concept is not specific enough to qualify its own role, the right move is to create a more specific concept in the graph; if contextual qualification is genuinely needed, it belongs in the fragment's prose annotation.

---

### `fragment_review`

Per-reviewer decisions on a fragment. Kept separate from the fragment row itself so that the approval threshold can grow (from one reviewer to two, or more) without a data migration. `fragment.status` is the aggregate state machine; `fragment_review` records the individual decisions that drove it.

```sql
CREATE TABLE fragment_review (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fragment_id  UUID NOT NULL REFERENCES fragment(id) ON DELETE CASCADE,
    reviewer_id  UUID NOT NULL REFERENCES app_user(id) ON DELETE RESTRICT,
    decision     TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
    comment      TEXT,
    reviewed_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (fragment_id, reviewer_id)
);

CREATE INDEX fragment_review_fragment_idx ON fragment_review (fragment_id);
```

**`UNIQUE (fragment_id, reviewer_id)`** prevents a reviewer from submitting multiple decisions for the same fragment. A reviewer who changes their mind updates their existing row rather than inserting a new one.

**Approval threshold.** The transition from `submitted` to `approved` is governed by a parameterised service function that counts approving reviews excluding the fragment's creator (`reviewer_id != fragment.created_by`). Phase 1 threshold is one such review; the threshold is a configuration value so it can be raised later without touching route handlers. Admins can approve unilaterally regardless of threshold.

---

### `prose_chunk` (scaffolded; populated in Phase 3)

Scaffolded now so prose annotations are stored and the table structure is stable before embedding generation begins.

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE prose_chunk (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    content_type    TEXT NOT NULL
                        CHECK (content_type IN ('concept_annotation', 'fragment_annotation', 'blog_post')),
    source_id       TEXT NOT NULL,      -- concept.id, fragment.id (UUID as text), or blog post slug
    chunk_text      TEXT NOT NULL,
    embedding       vector(1536),       -- populated in Phase 3; null until then
    created_at      TIMESTAMPTZ DEFAULT now()
);

-- Created in Phase 3 once embeddings are populated
-- CREATE INDEX prose_chunk_embedding_idx
--     ON prose_chunk USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

The embedding dimension (1536) matches OpenAI `text-embedding-3-small`. **This dimension is fixed at table creation.** Changing it requires dropping and recreating the column and re-embedding the entire corpus. Pin the embedding model before creating the table and do not change it without a documented migration plan.

---

## Dependency notes

### `app_user`

The `fragment` table references `app_user(id)` via `created_by`; the `fragment_review` table references `app_user(id)` via `reviewer_id`. The `app_user` table is defined in `docs/architecture/tech-stack-and-database-reference.md` (under "User infrastructure tables"), which is the authoritative definition for all user infrastructure tables. This document covers only the fragment data model; user infrastructure is out of scope here.

### `movement`

The `fragment` table references `movement(id)` via `movement_id`; the `movement_analysis` table references `movement(id)` via `movement_id` (with a `UNIQUE` constraint to enforce one analysis per movement). The `movement` table — along with `composer`, `corpus`, and `work` — is defined in `docs/architecture/tech-stack-and-database-reference.md` (under "Music works infrastructure"). This document assumes those tables exist and does not re-specify them.

### `blog_post`

The `prose_chunk` table permits `content_type = 'blog_post'`, and `ADR-006` adds `language` and `source_post_id` columns to a `blog_post` table. The `blog_post` table is a Phase 2 concern and will be formally defined in Phase 2 design documents. At that point this document should be updated to cross-reference it.

---

## The `summary` JSONB schema

### Version history

| Version | Status | Notes |
|---|---|---|
| 1 | Current | Initial schema; established at project start |

Every record carries a top-level `version` integer. Code that reads `summary` must check `version` before interpreting fields. A migration script in `scripts/migrations/` must exist for every version transition.

### Full schema — version 1

```json
{
  "version": 1,

  "key": "A major",
  "meter": "4/4",

  "actual_key": {
    "value": "A major",
    "confidence": 0.92,
    "auto": true,
    "reviewed": false
  },

  "music21_version": "9.1.0",

  "concepts": ["PerfectAuthenticCadence"],

  "properties": {
    "CadenceFunction": "Independent",
    "PhraseClosure": ["ClosesConsequent"],
    "ECP": false
  },

  "concept_extensions": {}
}
```

**Harmony does not live here.** Chord-level harmonic analysis is stored at movement level in the `movement_analysis` table — per-event, mutable, reviewable — and sliced by the fragment's bar/beat range at read time. See the "Harmonic analysis: movement-level single source of truth" section below. A fragment's `summary` carries only what is specific to the fragment: notated key/meter, inferred local key, the concept tags, their property values, and any genuinely fragment-scoped extensions (e.g. `post_evasion_harmony` for an evaded cadence).

### Field reference

**`version`** *(integer, required)*
Schema version. Currently always `1`. Increment on any breaking change. See versioning policy below.

**`key`** *(string, required)*
The notated key signature of the passage, as a canonical string: `"A major"`, `"D minor"`, `"F# major"`. **Taken from the movement record, not the notation** — MEI encodes `<keySig sig="4f"/>` with no mode, which is A♭ major and F minor alike, so key is not recoverable from the score however carefully it is parsed. It is curated per movement in the corpus manifest for exactly that reason (M6, Component 11 Step 10). High-reliability; not flagged as auto.

**`meter`** *(string, required)*
The notated time signature: `"4/4"`, `"3/8"`, `"6/8"`. **Derived from the MEI, at the fragment's own first measure** (`mc_start`). Two points, both learned the hard way (M18):

- *From the notation, not the manifest.* Meter was hand-carried per movement alongside `key`, and 21 of 54 movements disagreed with their own score — which put a meter on 76 fragments that their bars were never in. Unlike key, meter is fully derivable, so nothing curates it now: `services.mei_meter.starting_meter` fills the movement record at prep time, and the manifests no longer carry the field.
- *At the fragment, not at the movement.* A fragment sits in one place, so it records the meter sounding **there**. This differs from the movement's opening meter only where a movement changes meter mid-piece — two do (K331/i from mc 111, K284/iii from mc 248) — but labelling a fragment after such a change with the opening signature would simply be wrong.

Written by `parseMeiMeterAtMc` on the tagging path and `services.mei_meter.meter_at_mc` on the server; the movement record is the fallback when the MEI cannot be read. High-reliability; not flagged as auto.

**`actual_key`** *(object, optional)*
The key inferred by music21's probabilistic key analysis (or carried over from a pre-existing tonicisation annotation where one is available). Distinct from `key` because passages may be in a key other than the movement's key signature (e.g. a tonicised region). Contains:
- `value` *(string)* — inferred key, same canonical format as `key`
- `confidence` *(float, 0.0–1.0)* — the machine's confidence score at time of generation
- `auto` *(boolean)* — `true` when the value has not been edited by a human; `false` after a human correction
- `reviewed` *(boolean)* — `false` until an annotator has explicitly confirmed or corrected this object

**Editability during tagging.** `actual_key` is editable in the tagging UI. An annotator can confirm (flip `reviewed` to `true`, leave `auto: true`) or correct (edit `value`, flip `auto: false`, `reviewed: true`). `confidence` is preserved as provenance — the machine's original claim — even after a human edit. The rule is: `confidence` is only meaningful when read alongside `auto: true`; on records where `auto: false`, ignore it.

Fields with `auto: true` are flagged in the tagging UI as "auto-generated — review required." Annotators correct them via structured edit, not free text.

**`music21_version`** *(string, required when any auto field is present)*
The version of music21 used to generate the auto-extracted fields (e.g. `"9.1.0"`). Stored so records generated by an older version can be identified and re-processed after a library upgrade that changes analysis output. In the DCML-only path (Component 5, option b) where no music21 analysis runs, this field stores the sentinel `"none"` or `null`; the Pydantic model accepts both.

**`concepts`** *(array of strings, required)*
Ordered list of concept `id` values applied to this fragment, matching the entries in `fragment_concept_tag`. The first entry is always the primary concept. This array is denormalised from the join table for convenience in AI reasoning contexts where both the tag and the summary are consumed together; `fragment_concept_tag` is authoritative for querying.

**`properties`** *(object, optional)*
Instance-level property values, keyed by `PropertySchema.id`. Values are a single string (`ONE_OF` cardinality), an array of strings (`MANY_OF` cardinality), or a JSON boolean (`BOOL` cardinality, ADR-019). Every string value is a `PropertyValue.id` from the knowledge graph schema. Validated against the applicable schemas at write time by the Pydantic layer.

```json
{
  "CadenceFunction": "Independent",
  "PhraseClosure": ["ClosesConsequent"],
  "ECP": false
}
```

(Schemas and values as seeded in `backend/seed/domains/cadences.yaml`. An earlier version of this example used `SopranoPosition` and `CadentialElaboration`, which the seeded domain does not define — corrected 2026-10-08, Track E stage E0.)

A missing key means no value was supplied for that schema. A `required: true` schema with no value will fail Pydantic validation before the record is written.

**`concept_extensions`** *(object, optional)*
Concept-type-specific data declared by one or more of the fragment's concepts via their `capture_extensions` spec (see `docs/architecture/capture_extensions.md`). Keyed by field name as a flat namespace: if two of the fragment's concepts both declare the same field (e.g. both declare `harmony`), they share a single value — there are never two copies of the same analytical fact on one fragment. Concept-spec authors are responsible for ensuring that field names are either genuinely shared (same semantics, same type) or renamed to avoid collision.

For most fragments this object is empty. It is populated when a concept declares a field that is not already captured by (a) the base schema, (b) `movement_analysis` (e.g. harmony), or (c) a sub-fragment via `CONTAINS`. `prior_cadence_pointer` on a `ClosingSection` is the canonical example.

---

## Harmonic analysis: movement-level single source of truth

Chord-level harmonic analysis is a property of the notes in a movement, not of any particular fragment's interpretation of them. A single bar-and-beat position cannot simultaneously be "a ii6" in one fragment and "a IV" in another; there is one harmony and all fragments covering that position see it. We therefore store harmonic analysis once, at movement level, in `movement_analysis`, and slice by `(bar_start, bar_end, beat_start, beat_end)` at read time when a fragment needs it.

Consequences:

- A fragment's `summary` never persists a `harmony` array. Any consumer that needs harmony for a fragment queries the service layer, which reads from `movement_analysis` using the fragment's range.
- Corrections are universal. When an annotator corrects a chord while tagging fragment A, the write updates the event in `movement_analysis`; fragment B, which covers the same bar, sees the same corrected value next time it is displayed.
- Review state is per-event in `movement_analysis`, not per-fragment. "All `auto: true` harmony entries in this fragment's range have been reviewed" is a single query against `movement_analysis` scoped to the fragment's range.
- Cross-corpus queries ("find all bars containing a ii6 chord in minor keys") are direct queries against `movement_analysis`, not fragment-by-fragment walks.

### Harmonic rhythm and event durations

Each entry in the harmonic timeline is a **change event**: it asserts that, starting at this beat, the harmony is `X`. The event extends in time until the next event, or to the end of the movement if it is the last. This captures variable harmonic rhythm (one chord per beat, one per bar, mid-bar changes) without requiring the array to be dense.

Editing operations therefore decompose into four primitives:
- **Insert**: add a new event at beat `B`.
- **Delete**: remove an event; the preceding event now extends through its position.
- **Move boundary**: change an existing event's `beat` value.
- **Edit chord**: change the chord identity (`root`, `quality`, `inversion`, `numeral`, …) of an existing event without changing its beat.

The tagging UI exposes these primitives directly. Moving a boundary and editing a chord are categorically different operations and the UI should not conflate them.

---

## Fragment approval and harmony review

Before a fragment can move from `submitted` to `approved`, the service layer enforces:

1. Every `actual_key` object with `auto: true` must have `reviewed: true`. (If `actual_key` is absent, this check is vacuous.)
2. Every harmony event in `movement_analysis` whose position falls within the fragment's `[bar_start, beat_start] .. [bar_end, beat_end)` range must have `reviewed: true` — but only if the fragment's concepts include at least one that requires harmony review. For fragments whose concepts do not capture harmony (e.g. a Hemiola), this check is skipped; the harmonic context is still displayed when rendering the fragment, but unreviewed events do not block approval. **As built (updated 2026-07-26, Component 11 Step 10 / M6):** the range query matches on `mc` (`event.mc >= mc_start AND event.mc <= mc_end`) for every event carrying one, which is unique per ending and per section and so needs no `volta` filter; the `(mn, volta)` test remains only for an event with no `mc`. The beat bounds clip the boundary measures, so the gate now checks exactly the `[bar_start, beat_start] .. [bar_end, beat_end)` range this paragraph specifies rather than whole measures — it previously demanded review of events outside the fragment. The "deferred to Component 3" simplification described here has therefore landed early: it turned out to be necessary, not merely cleaner, because on a movement whose numbering restarts the `mn` range matches both passes and, on K331/ii, the MEI's `@n` and the DCML `mn` disagree outright. See ADR-015 and ADR-036.

Which concepts require harmony review is determined by their `capture_extensions` spec (see `docs/architecture/capture_extensions.md`): a concept that declares a `harmony` extension is asserting that harmony matters for its analysis, and approval of fragments tagged with that concept therefore depends on the harmony events in their range being reviewed.

The service layer endpoint `POST /api/v1/fragments/{id}/approve` returns a 422 with a structured error listing the specific unreviewed entries if either check fails.

**Review at the event level, not the fragment level.** Because review state lives on individual events in `movement_analysis`, a reviewer's work on fragment A satisfies the review gate for any later fragment B that covers overlapping events. This is a feature, not a bug: a reviewer has already made the analytical call on those chords, and the system should not ask for the same call to be made again.

---

## Fragment delete permissions

Who may delete a fragment is enforced exclusively by the service layer (`FragmentService.delete()`), not inline in the route handler:

| Fragment status | Creator | Admin |
|---|---|---|
| `draft` | Yes | Yes |
| `submitted` | Yes | Yes |
| `rejected` | Yes | Yes |
| `approved` | **No** | Yes |

Annotators may delete their own `draft`, `submitted`, or `rejected` fragments. `approved` fragments require admin privileges. Non-creator editors cannot delete any fragment regardless of status.

**Cascade confirm guard.** Deleting a parent fragment cascades to all child (sub-part) fragments via the `ON DELETE CASCADE` on `parent_fragment_id`. Because this can remove many sub-parts, the service requires an explicit `confirm_cascade: true` field in the request body (or a `?dry_run=1` query parameter that returns the child count without deleting) and refuses to proceed without it. The response includes the count of child fragments removed.

**`movement_analysis` is not deleted.** Harmony events in `movement_analysis` are movement-level, not fragment-owned. Deleting a fragment removes the `fragment`, `fragment_concept_tag`, and `fragment_review` rows (and cascaded sub-part rows); `movement_analysis` is unaffected.

---

## Fragment edit and revision semantics

Who may edit: the creator and admins. Non-creator editors cannot edit a fragment.

Editing the analytic content of a fragment — concept tags, `summary` fields, properties, stages, bar/beat range, harmony review state — has the following effect on `status`:

| Current status | After analytic content edit | `fragment_review` rows |
|---|---|---|
| `draft` | Stays `draft` | Unchanged |
| `submitted` | Stays `submitted` | **Cleared** |
| `approved` | Returns to `submitted` | **Cleared** |

Editing non-analytic fields that cannot invalidate a prior review — currently `prose_annotation` only — is permitted on any status without triggering a status change or clearing reviews.

**Rationale.** Prior analytical approval does not survive a change to the analysis. The revised fragment re-enters the review queue at `submitted`, and the cleared `fragment_review` rows ensure the approval threshold is computed against the new state, not the old one. When the service returns the updated fragment it includes the resulting `status` value so the UI can surface "this edit returned the fragment to review" when applicable.

The atomic parent+child write from the submission path is reused for edits that change stage bounds or add/remove sub-parts: the service rewrites all affected child fragments transactionally, and the containment check runs before the transaction begins.

---

## Cross-database join pattern

Fragment records in PostgreSQL join to concept nodes in Neo4j via `concept_id` strings. The pattern used throughout the application:

```python
# 1. Query Neo4j for the subtype tree of a concept
subtypes = graph_service.get_subtypes(concept_id="Cadence")
# Returns: ["Cadence", "AuthenticCadence", "PerfectAuthenticCadence", ...]

# 2. Query PostgreSQL for fragments tagged with any concept in that set
fragments = await fragment_repo.get_by_concept_ids(
    concept_ids=subtypes,
    status="approved"
)
```

This two-step pattern is the canonical approach. No component queries across database types in a single call. The service layer owns the join logic; route handlers call the service, not the databases directly.

**Concept-scoped browse.** The Component 8 browse query (`GET /api/v1/fragments?concept_id=...&include_subtypes=true`) uses this same two-step pattern. The PostgreSQL step joins on `fragment_concept_tag.concept_id` regardless of `is_primary`, so a fragment appears under any concept it is tagged with — not only its driving concept. Result rows are `DISTINCT`-ed so a fragment carrying multiple in-set tags appears once. This query is implemented as a reusable service function (`FragmentService.list_by_concept`) so Phase 3's AI reasoning layer can call it from tool-calling context; see the "Fragment browsing as the precursor to AI retrieval" forward-compatibility note in `docs/roadmap/phase-1.md`.

**Referential integrity:** there is no database-enforced foreign key between `fragment_concept_tag.concept_id` and Neo4j. Integrity is maintained by the Pydantic validation layer at write time: before any fragment record is persisted, the validation layer verifies that every `concept_id` in the tag list exists in Neo4j. A write that references a non-existent concept is rejected with a descriptive error before it touches any database.

---

### `movement_analysis`

The authoritative record of beat-level harmonic analysis for each movement. Created by the analysis-ingestion task dispatched on MEI upload (trigger and smart-merge policy: `docs/adr/ADR-004-music21-pipeline-trigger.md`; execution mode — in-process by default: `docs/adr/ADR-034-in-process-task-execution.md`). One row per analysed movement; the preprocessing service slices the relevant beat range at read time when a fragment needs harmony data, and writes back into the same row when an annotator corrects a chord.

```sql
CREATE TABLE movement_analysis (
    id                 UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    movement_id        UUID UNIQUE NOT NULL REFERENCES movement(id) ON DELETE CASCADE,
    events             JSONB NOT NULL,       -- per-event harmonic timeline; see structure below
    music21_version    TEXT NOT NULL,        -- version used for the initial auto-analysis
    created_at         TIMESTAMPTZ DEFAULT now(),
    updated_at         TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX movement_analysis_music21_version_idx ON movement_analysis (music21_version);
CREATE INDEX movement_analysis_events_gin        ON movement_analysis USING GIN (events);
```

**`movement_id`** is a foreign key to the `movement` row. `UNIQUE` enforces one analysis record per movement. The previous free-text key (`{composer}/{corpus}/{work}/{movement}`) is a path convention, not a database identity; it has no place as a primary key.

**`events`** stores the complete per-event harmonic timeline for the movement as a JSONB array. Each event has the shape:

```json
{
  "mc": 18,
  "mn": 17,
  "volta": null,
  "beat": 3.0,
  "local_key": "D minor",
  "root": 2,
  "quality": "minor",
  "inversion": 1,
  "numeral": "ii6",
  "root_accidental": null,
  "applied_to": null,
  "extensions": [],
  "bass_pitch": null,
  "soprano_pitch": null,
  "source": "DCML",
  "auto": false,
  "reviewed": true
}
```

| Field | Type | Description |
|---|---|---|
| `mc` | integer | DCML measure count — a monotonically increasing linear index across the entire movement, unambiguous across repeat endings and split bars. Null for manually-inserted events and music21-auto events where no DCML source exists. The natural stable key for DCML smart-merge operations. |
| `mn` | integer | Notated measure number, corresponding to MEI `<measure @n>`. 0 for the pickup bar; 1-indexed for all others. Repeats across different endings when the same notated number appears in more than one `<ending>` element (e.g. both the first- and second-ending bars at the same notated slot carry `mn=12`). Both halves of a split bar at a repeat boundary share the same `mn`. |
| `volta` | integer or null | The ending number (1, 2, …) when the event falls inside a `<ending>` element; `null` for measures outside any repeat ending. Together with `mn`, uniquely addresses the measure in the MEI source. |
| `beat` | float | Beat position within the bar, 1-indexed. Beat 1.0 is the downbeat. |
| `local_key` | string | The prevailing local key at this event, in canonical form: `"A major"`, `"D minor"`. Corresponds to DCML's `localkey` column or to music21's running key estimate. Required for interpreting `root` and `numeral`. |
| `root` | integer | Scale degree of the chord root in `local_key` (1–7). |
| `quality` | string | `"major"`, `"minor"`, `"diminished"`, `"augmented"`, `"half-diminished"`, `"dominant-seventh"`. |
| `inversion` | integer | Root position = 0; first = 1; second = 2; third = 3. |
| `numeral` | string | Roman numeral with figured bass, e.g. `"ii6"`, `"V7"`. Does not include a flat/sharp prefix; if the root is altered, see `root_accidental`. |
| `root_accidental` | string or null | `"flat"` when the numeral carries a `b` prefix in the source notation, `"sharp"` for a `#` prefix, `null` otherwise. This is a notational fact, not an analytical interpretation: it records that the root lies a half-step below (or above) the diatonic degree, without asserting why. Whether this constitutes modal borrowing is a knowledge-graph-level label, not an event field. |
| `applied_to` | string or null | For secondary functions: the Roman numeral of the tonicised degree, e.g. `"V"` for `V/V`. `null` for non-applied chords. |
| `extensions` | array of strings | Chord extensions beyond the seventh, e.g. `["9"]` for `V7(9)`. Empty array when none. |
| `bass_pitch` | string or null | Scientific pitch notation of the lowest sounding note, e.g. `"E4"`. Not present in DCML TSV files; always `null` for DCML-sourced events. May be populated by a later music21 top-up pass without changing `source`. |
| `soprano_pitch` | string or null | Scientific pitch notation of the highest sounding note, e.g. `"A5"`. Same provenance constraint as `bass_pitch`. |
| `source` | string | Provenance: `"DCML"`, `"WhenInRome"`, `"music21_auto"`, or `"manual"`. Per-event: a movement can legitimately have DCML entries for most bars and `music21_auto` for the rest. |
| `auto` | boolean | `true` while the entry has not been edited by a human; `false` after a human edit (which also sets `source` to `"manual"`). |
| `reviewed` | boolean | `false` until an annotator has explicitly confirmed or corrected this entry. |

Event durations are implicit: each event extends in time until the next event, or to the end of the movement if it is the last. See "Harmonic rhythm and event durations" above.

**Reliability classes:** High-reliability fields (`root`, `quality`, `inversion`) are derivable mechanically and are expected to be correct without review in most cases. Medium-reliability fields (`numeral`, `local_key`) are probabilistic and must always be reviewed before a fragment whose range covers them can be approved. `bass_pitch` and `soprano_pitch` are not populated for DCML-sourced events and are always `null` until a music21 top-up pass fills them in.

**Phase 1 note on `bass_pitch` / `soprano_pitch`.** As of Phase 1, no music21 top-up pass exists — the `music21_auto` branch in `ingest_analysis.py` raises `NotImplementedError`. For DCML-sourced events these fields remain `null` indefinitely. Component 6 introduces the top-up pass; until then, any query that filters on `bass_pitch IS NOT NULL` or `soprano_pitch IS NOT NULL` will return no results for DCML corpora.

**Mutability.** `events` is mutable. When an annotator corrects a chord in the tagging UI, the service layer finds the matching event by `(mn, volta, beat)` and updates it in place: sets the new chord fields, flips `source` to `"manual"`, sets `auto: false` and `reviewed: true`. For DCML-sourced events `mc` provides an additional stable cross-check, but `(mn, volta, beat)` is the universal event identity across all source types. The fragment that triggered the edit is not where the value lives — the fragment just provided the context in which the correction happened.

**Re-analysis smart merge.** If the MEI source is corrected and music21 is re-run for a movement, the re-analysis task must not clobber manually-reviewed events. The merge policy:

- Events with `source = "manual"` or `reviewed = true` are preserved unchanged.
- Events with `source in ("music21_auto", "DCML", "WhenInRome")` and `reviewed = false` are replaced by the new analysis.
- New events from the re-analysis that did not exist at their `(mn, volta, beat)` position are inserted.
- Events that existed before but are not present in the re-analysis (because a bar was deleted or a harmony change removed) are dropped unless `reviewed = true`, in which case they are preserved and flagged for human reconciliation.

Any fragment whose range overlaps a changed event is flagged for re-review. The flagging mechanism is implemented by the correction workflow documented in the Phase 1 roadmap.

**`music21_version`** identifies the version used for the initial auto-analysis. After corrections and re-analyses, this column continues to reflect the most recent re-run — individual manually-reviewed events may predate it, but the column is a useful coarse filter for "which movements were last touched by which music21 version."

### Concurrent corrections

Two annotators may land on the same chord with different opinions. The current policy is **last-reviewer-wins**: the second write replaces the first. For Phase 1 this is acceptable given the small, coordinated annotator team. When the team grows, add a `movement_harmony_audit` table that records the before/after of every `manual` edit, so that disagreements are visible and reconcilable. Do not build the audit table speculatively — build it the first time a disagreement actually matters.

---

## Versioning policy

### What requires a version bump

A version bump is required for any change that would cause existing code reading `version: 1` records to misinterpret a field. This includes:

- Renaming any field
- Changing a field's type (e.g. string to integer)
- Removing any field
- Changing the semantics of an existing field (e.g. changing a property value reference from concept id to MIDI number)
- Changing the structure of `actual_key`, `properties`, or `concept_extensions` in ways that existing consumers cannot safely ignore

### What does not require a version bump

- Adding a new optional top-level field (provided consumers ignore unknown fields)
- Adding a new permitted value to `properties`
- Adding new keys to `concept_extensions` that correspond to new concept-level capture extensions

### Migration procedure

1. Increment `version` in this document and update the version history table.
2. Write a migration script at `scripts/migrations/summary_v{N}_to_v{N+1}.py` that reads all records at version N and writes updated records at version N+1. The script must be idempotent (safe to re-run) and must operate in batches to avoid locking the table.
3. Run the migration in a test environment against a copy of production data.
4. Run in staging; verify no records remain at version N.
5. Run in production.
6. Update the Pydantic model for `summary` to reflect the new schema.

Old-version records should never persist in production after a migration is complete. Code that reads `summary` and encounters an unexpected version should raise an exception, not silently misinterpret the data.

---

## What the summary does not contain

The following do not belong in `summary` and should never be added:

**Things that belong in the knowledge graph:** concept definitions, relationship types, PropertySchema metadata, pedagogical sequencing information. These are stable across all instances of a concept and live in Neo4j.

**Things that belong in the fragment table columns:** `bar_start`, `bar_end`, `mc_start`, `mc_end`, `status`, `prose_annotation`, `repeat_context`, `data_licence`, `movement_id`. These are first-class columns because they are used as filter, sort, and render conditions in queries and because they carry identity / foreign-key semantics that JSONB cannot express. `mc_start`/`mc_end` belong here rather than inside `summary` because they are operands passed directly to the rendering API on the common read path; a join or JSONB extraction for every render call would be unnecessary overhead.

**Things that belong in `movement_analysis`:** chord-level harmonic events — their bar and beat positions, roots, qualities, inversions, Roman numerals, bass and soprano pitches, source provenance, and review state. Harmony is movement-level, not fragment-level; see "Harmonic analysis: movement-level single source of truth" above. A fragment's `summary` never duplicates the harmony for its range.

**Things that belong in `fragment_concept_tag`:** the concept membership relation. The `concepts` array in `summary` is a denormalised read convenience, not the source of truth.

**Free-text explanatory prose:** the prose annotation field is stored in `fragment.prose_annotation`, not inside `summary`. The vector embedding of that text will live in `prose_chunk`. Mixing structured data and prose in the JSONB would make both harder to query and to evolve.
