# Phase 2 — Non-AI User Features: Design & Roadmap

**Status:** agreed 2026-07-15; adopted as the Phase 2 roadmap. Component
order, the cross-cutting decisions, and the exercise design (Component 15 →
[`component-15-exercises.md`](component-15-exercises.md)) are settled;
per-component implementation plans (starting with
[`component-10-foundations-public-read-path.md`](component-10-foundations-public-read-path.md))
are drafted as each component begins.

**Amended 2026-10-08:** Track E (Editorial Acceleration) is inserted between
Components 12 and 13, and the "no AI layer" scope is narrowed to *user-facing*
AI (ADR-041). See [`track-e-editorial-acceleration.md`](track-e-editorial-acceleration.md).

## Purpose

Phase 2 turns the Phase 1 knowledge asset — a populated fragment database, a
seeded cadence domain, and the Verovio rendering infrastructure — into a
publicly usable product: a concept glossary, user accounts, collections with a
presentation mode, exercises, and a blog with scrollytelling. No user-facing
AI layer; that remains Phase 3. Editorial-side machine assistance (candidates,
defaults, consistency checks, model critique), used only by editors and never
writing approved data without a human action, is permitted from Phase 2 per
`../adr/ADR-041-editorial-machine-assistance-and-provenance.md` (Track E).

The feature scope is defined in `../architecture/project-architecture.md`
§ Phase 2. This document turns that scope into components, an order, and a
decisions log, and slots in the debt carried out of Phase 1.

**Inputs:**

- `phase-2-entry-backlog.md` — the debt and deferral register (§2 security
  items are gated on "before any public URL exists")
- `../reports/component-9-reports/issues-deferred-for-phase-2.md` — editorial
  tool issues and small bugs found at the end of the Component 9 campaign
- `../architecture/extended-features.md` — two items promoted into Phase 2
  scope: the Concept Glossary and Presentation Mode for Collections
- `../architecture/roles-and-permissions.md` — the Phase 2 role model,
  registration flow, moderation, and data-rights decisions (new)

---

## What Phase 2 Delivers

- A public, unauthenticated read surface: approved fragments (browse by
  concept + fragment detail) and a concept glossary generated from the
  knowledge graph. **The corpus browser and whole-movement score viewer
  remain editorial** in Phase 2 — the viewer is the tagging surface; a
  read-only public score viewer is a possible later feature, not Phase 2
  scope
- Public registration (invite-only at first) with the full role model:
  anonymous, registered, editor, author, admin
- Collections: user-curated, ordered, annotated fragment lists with
  read-only sharing, snapshot import, and a classroom presentation mode
- Exercises: graph-driven multiple-choice identification and listening
  exercises with item-level progress tracking (design in
  `component-15-exercises.md`)
- A blog with scrollytelling layout: prose interleaved with Verovio-rendered,
  playable fragments, authored in a block editor with a fragment picker
- The Phase 1 security and infrastructure debt retired (signed-URL end state,
  PyJWT, rate limiting, security headers, token storage)

---

## Component Order & Dependencies

Components continue Phase 1's numbering (Phase 1 ended at Component 9).

```
10. Foundations & public read path     ── security debt gate; horizontal
    │                                     rendering spike runs here
    ▼
11. Concept Glossary                   ── first public feature; no accounts
    │
    ▼
12. User infrastructure                ── roles, registration, user state,
    │                                     moderation, data rights, topbar
    ▼
Track E — Editorial acceleration       ── inserted 2026-10-08; E0–E4 here,
    │                                     E5–E6 may interleave with 13–14
    ▼
13. Collections                        ── first user-owned content
    │
    ▼
14. Presentation Mode                  ── thin display layer over 13
    │
    ▼
15. Exercises                          ── design agreed (component doc);
    │                                     needs 12's exercise tables
    ▼
16. Blog with scrollytelling           ── heaviest; de-risked by the spike
                                          in Component 10

Track M (parallel): editorial-tool repairs and UX debt — runs alongside,
prioritised opportunistically. M0 (fragment editor repair) was urgent; done.

Production launch (staging/production split, domain): postponed 2026-10-08;
docs/reports/production-launch-planning.md stays open.
```

Rationale for the order: cheapest-public-value first (glossary needs no
accounts), user infrastructure before anything user-owned, presentation mode
immediately after collections while the code is warm, exercises before blog
(agreed 2026-07-14), and scrollytelling last but de-risked early by a
rendering spike in Component 10.

Track E was inserted before Component 13 on 2026-10-08 because Components
13–16 all consume approved fragments, and editorial throughput, not
infrastructure, had become the constraint. See
[`track-e-editorial-acceleration.md`](track-e-editorial-acceleration.md) and
the report it came from,
[`../reports/editorial-acceleration-planning.md`](../reports/editorial-acceleration-planning.md).

---

## Component 10 — Phase 2 Foundations & Public Read Path

**Purpose:** retire the security debt that gates any public URL, open the
unauthenticated read surface, and de-risk the one big rendering unknown
(horizontal scroll) before anything is built on it.

### Security & infrastructure debt (backlog §2 — all gated on public launch)

In dependency order:

1. **Signed-URL end state — option (b).** Soundfonts-only public bucket;
   MEI/incipit/preview via presigned URLs. First task; prerequisite for
   ADR-009 enforcement. (`security-model.md` § 4) — ✅ landed `ff5e1f1`
   (2026-07-20)
2. **Public endpoints + ADR-009 enforcement.** Unauthenticated
   `approved`-only browse and fragment detail; ABC-corpus exclusion check.
   The licence serialiser already exists (Component 8).
3. **PyJWT migration** (replace python-jose), then flip the CI audit job
   from report-only to blocking. — ✅ landed `7080ee4` (2026-07-21)
4. **Token storage + full session UX.** Revisit ADR-016's localStorage
   exception: HttpOnly cookie vs full Supabase JS client (brings token
   refresh). Must land before public registration (Component 12).
   — ✅ landed `f40fba5` (2026-07-21; HttpOnly cookie, ADR-035)
5. **Rate limiting.** `slowapi` + Redis; starting limits already tabled in
   `security-model.md` § 2.
6. **Security headers.** CSP (drafted; `worker-src blob:` for Verovio WASM),
   HSTS, `nosniff`.
7. **OpenAPI docs exposure.** Gate or disable `/api/docs` in production.
8. **CORS for preview environments.** `ALLOWED_ORIGINS` env fallback —
   cheap, do when previews appear.
9. **pytest 9 + pytest-asyncio 1.x migration.** Dev-only; ride along when
   convenient.

### Horizontal rendering spike (scrollytelling de-risk)

A throwaway page that renders one movement as a single horizontal system
(Verovio `breaks` options / single-system layout) with scroll-synced MIDI
playback. Goal: learn whether Verovio fights us **months before Component 16,
not during it**. Output is a short findings report under `docs/reports/`,
plus any workaround notes. ADR-024's context modes and the one-system
rendering hook are the same machinery (backlog §4).

### Also in this component

- **Snapshot tests** (`tests/snapshots/`): populate the Verovio regression
  guards now — they gate the eventual Verovio 6.2.0 upgrade (ADR-013) and
  the spike will touch rendering options anyway.
- **Playwright e2e scaffold.** Phase 1 explicitly deferred browser tests;
  the public read path is the first surface worth covering.

---

## Component 11 — Concept Glossary

**Purpose:** every concept node becomes a public page — the cheapest public
feature (no accounts, no new data model) and the anchor that blog posts,
collections, and exercises will link to. Promoted from
`extended-features.md` § Concept Glossary with Inline Examples.

### Scope

- Concept page: prose definition, position in the `IS_SUBTYPE_OF` hierarchy,
  typed relationships to other concepts, and inline example fragments
  (pre-rendered previews + full Verovio/MIDI on expand).
- Concept index: browsable by domain, following the hierarchy.
- Read-only, anonymous; served by the Component 10 public path.

### Fragment selection (decided 2026-07-14)

- **Random 3** approved fragments tagged with the concept, with a **shuffle**
  button to re-draw. Previews are pre-rendered static SVGs (ADR-008), so
  re-draws are cheap.
- Selection pool: `approved` fragments joined via `fragment_concept_tag`
  (any tag, not only `is_primary` — same rule as browse), minus ADR-009
  exclusions.
- **Future editorial override ("featured"):** if curation is wanted later,
  add a nullable `featured_rank` integer to `fragment_concept_tag`; ranked
  fragments fill slots first, random fills the rest. No migration pain —
  documenting the option here is deliberate so the random-only launch does
  not paint us into a corner.

### Stubs and readiness gates (decided 2026-07-14)

- **Stub nodes are shown as such** — a stub page states the concept belongs
  to a not-yet-modelled domain ("Formal Function — not yet covered") rather
  than being hidden. It advertises scope honestly and keeps inbound links
  stable.
- **Definition revision is a gate on this component.** Concept `definition`
  prose was written for annotators; each concept page goes public only after
  an editorial pass. Track with a `definition_reviewed` boolean in the domain
  YAML (informational flag, like `stub`); unreviewed concepts render their
  hierarchy and fragments but a placeholder definition.

### Note on a doc inconsistency

`extended-features.md` says "`APPEARS_IN` edges do the curation work" —
that wording predates the decision that concept tags live in PostgreSQL
(`fragment_concept_tag`), not as Neo4j edges. Correct it when this component
is built.

---

## Component 12 — User Infrastructure

**Purpose:** public registration, the full role model, user state, and the
supporting product chrome (topbar, moderation, data rights). All decisions
recorded in `../architecture/roles-and-permissions.md`; summary here.

**Status: ✅ complete 2026-09-11** — 21 steps, plan and record in
[`component-12-user-infrastructure.md`](component-12-user-infrastructure.md).
The four scoping calls left open below (item 13's home, M17's slot, the M10
split, the collection DDL) were decided in the 2026-08-26 planning session and
are annotated in place.

Five Track M items closed with it (M4, M9, M13, M17, and M10's G1 half), and
the component grew two pieces its plan did not contain: **Spanish content**,
not just a Spanish interface (Steps 19b/19c — the inventory's claim that the
gap was data rather than code turned out to be wrong, and four of 55 endpoints
were accepting a language), and **cross-language concept search** (Step 21,
ADR-040), without which a Spanish tagger could read the tool but not search
it.

### Scope

- **Role model migration:** single `role` column → role *set* (join table
  with grant audit trail); new **Author** role distinct from Editor;
  `require_role()` becomes any-of; new `require_owner_or_role()` service
  helper as the second (and only other) sanctioned permission mechanism.
  Update `CLAUDE.md` / `CONTRIBUTING.md` invariants in the same change.
- **Registration:** email+password with mandatory verification, plus Google
  OAuth; default role `registered`. **Invite-only at launch**, opened to the
  public when Collections ship. Depends on Component 10's token-storage item.
- **User state schema** (sketches in `tech-stack-and-database-reference.md`):
  `collection`, `collection_fragment`, `exercise_result`, `reading_history`,
  profile fields. `exercise_result` and `reading_history` are created **now**,
  before their features exist — the "record from day one" principle.
  Reading history is opt-in, default off. *(Decided 2026-08-26: the
  `collection` / `collection_fragment` DDL itself waits for Component 13,
  designed against the real feature; Component 12's data-rights ADR records
  the FK-shaping deletion/tombstone rules now.)*
- **Data rights, designed in from the start:** JSON export of profile,
  collections, exercise history, reading history; account deletion deletes
  user-owned content but **reassigns editorial content (fragments, reviews)
  to a system user** — this rule shapes foreign keys, so it is a schema-time
  decision.
- **Minimal moderation tool:** report action on shared collections → admin
  queue → dismiss / unpublish share. See roles doc.
- **Topbar redesign:** the current three editorial links become a public nav
  — Fragments (browse by concept), Glossary, Blog, Collections, Exercises —
  plus a role-gated "Editorial" menu (corpus Browse / score viewer, Review,
  moderation queue, admin) and an account menu (profile, progress, logout).
  Note the corpus browser and whole-movement viewer sit in the Editorial
  menu, not the public nav (see § What Phase 2 Delivers). Treated as part of the responsive /
  design-system work below, not a standalone tweak. Fold in the design-debt
  register F8–F13 (shared button library, layout width tokens, etc. —
  `step-17-design-coherence-review.md`) where it overlaps.
  **Landed 2026-08-31 (Component 12 Step 13):** one shared `TopBar` replaces
  both the editorial `NavBar` and the minimal public header, so every surface
  carries the same frame. Public nav is Fragments + Glossary (the rest join as
  they ship); the Editorial menu holds Corpus, Concept tree, Review, and for
  admins Moderation and People; the account menu holds Profile, Progress and
  sign out. Below `sm` the three groups collapse into one disclosure panel per
  `DESIGN.md` § 7.4. The F8–F13 fold-in remains Step 14's.
  **F10 and F12 landed 2026-09-01 (Step 14a).** Six layout-width tokens replace
  eighteen scattered magic numbers, and one `Button` component replaces the
  primary/secondary/destructive/quiet shapes that had been re-declared across
  eighteen module stylesheets. The score viewer's 1200px unified up to 1280
  after an A/B on a 48-bar render (see the component plan). Score-surface
  chrome was deferred and then **completed 2026-09-03**, adding the two shapes
  the library still lacked: `SegmentedControl` (with its single-option
  `ToggleButton`) and `IconButton`. That closes **F12** — the three segmented
  controls that disagreed about what "selected" looks like are one component,
  both transport rows are one, and `HarmonyPanel`'s buttons, in F12's original
  scope but missed by the first pass, use the shared `Button`.
  **F8, F9, F11 and F13 stay in the backlog**, untouched.

### Mobile — supported-surface matrix

Decided direction: a per-surface support matrix, not blanket "mobile support".
`DESIGN.md` needs a responsive addendum (breakpoints, nav pattern) as part of
the topbar work.

| Surface | Mobile support |
|---|---|
| Glossary, blog reading, fragment detail, collection viewing | Full |
| Exercises (esp. listening — no notation needed) | Full |
| Collection editing | Degrade gracefully |
| Tagging tool, blog authoring, admin, presentation mode | Desktop-only |

**Landed 2026-08-31 (Component 12 Step 12):** the addendum is in `DESIGN.md`
§ 7 — breakpoints, the mobile nav pattern, layout-width set, touch-target
minimum, and this matrix, which § 7.2 now carries authoritatively. The Verovio
narrow-width check is done: below a ~552px viewport notation is *optically
scaled* (Verovio's pageWidth is clamped at 480px and the SVG is CSS-scaled to
fit) rather than reflowed, which is accepted and recorded as intended; bracket
overlays stay aligned through the downscale and no public surface scrolls
horizontally at any width. Guarded by `frontend/e2e/narrow-width.spec.ts`. Two
scoped follow-ups (glossary example-card layout below `sm`; sub-part label
scaling, folded into M5) went to Component 12 Step 14.

Still open: the scrollytelling fallback layout on phones (a Component 16
design decision).

### Carried in from the Component 11 triage (2026-08-25)

Francisco's read-through of the glossary and the tagging tool after Step 13F
produced fourteen items. The bugs were fixed inside Component 11; **the seven
below were deferred here in full** rather than landing piecemeal at the
component's close. Each is triaged, grounded in code, and costed in
[`../reports/component-11-reports/component-11-triage.md`](../reports/component-11-reports/component-11-triage.md)
— read that before scoping, since three of them are smaller than they look.

| # | Item | Why it lands here | Cost note |
|---|---|---|---|
| 8 | **Stage component value names are far too long** — "Pre-dominant on Scale Degree 4 (IV, ii, ii6, …)" is what an editor reads on every cadence they tag. Wants a short/long pair. | Editorial copy plus a small schema change | Recommended shape is a `short_name` on `PropertyValueYAML`, with forms using `short_name ?? name` and the glossary keeping `name`. Note `PropertyValueYAML.aliases` is **already seeded to Neo4j and read by nothing** — a cheaper but semantically muddier route |
| 9 | **Rare properties (`Covered`, `Unison`) shown inline** — should sit under an "Other" grouping | Design pass | **The mechanism already exists**: ADR-023 `group` on the `HAS_PROPERTY_SCHEMA` edge, already rendered as a labelled cluster, already used by `Cadence`'s `closure` group. Clustering is three YAML lines and no code. Only *collapsing* them needs UI work |
| 10 | **Cancel/Delete at the panel top, Save/Submit at its foot** — unify | Design-system work; folds into the topbar/`DESIGN.md` pass alongside F8–F13 and M5 | Pure layout, no state coupling. Wrinkle: the row must read well with two buttons (create) and four (edit), and `DESIGN.md` has no precedent for a destructive action in this panel. **Done 2026-09-01 (Step 14a):** the header was removed rather than emptied. A read-through then found the tool had three action grammars and the fix had added a fourth, so the second pass replaced all of them with one — `DESIGN.md` § 5 "Action blocks" |
| 11 | **Radio and checkbox pairs look alike** — an exclusive choice and a multi-select are visually indistinguishable, so the control does not say whether a second click replaces or adds | Same design pass | Presentation switches on **value count, not cardinality** (≤2 inline, >2 popover), which is by design. With 0px radii and tonal-only depth the usual circle-vs-square cue is weak. A design check, not a code fix. **Done 2026-09-01 (Step 14a):** the check found them not weak but *identical*. Fixed by taking the BOOL toggle as the model — only the indicator well changes colour, a MANY_OF option is a BOOL, a ONE_OF option gets a centred mark. No explanatory text; the dropdown presentation got the same mark. A further pass unified the whole sidebar control set on the same model: one 16px mark (property / BOOL / stage swatch, previously 16 / 24 / 14), flat rows, whole row clickable, and one ⓘ implementation replacing three |
| 12 | **A fragment too short for its stages shows no stages at all**, silently | The one bug-like item; small, but wants the design pass's copy | **The detection is already written and correct**: `computeAutoPrePopulate` sets `blocked`, empties the assignments, and its own docstring says the caller "should surface a UI note" — the caller stores it, uses it to block submission, and never renders it. Only the notice is missing |
| 13 | **Capture extensions are declared, seeded, and never captured** | ~~Genuinely unowned; scheduled here rather than thematically at home~~ **Re-homed to Component 15 (2026-08-26)** — capture work with no relationship to user infrastructure; 15 is where its absence bites (exercisability) | Four are declared (`post_evasion_harmony`, `prior_ac_pointer`, `prior_cadence_pointer` ×2) and persisted on the concept node; `summary.concept_extensions` is an always-empty slot. `harmony_gate` is the only implemented type — and the only one needing no capture UI. For `ReopeningHalfCadence` the pointer is not optional detail: per `cadences-design.md` the concept exists *because* the relationship is captured that way, so tagging one today records the concept but not what makes it that concept |
| 14 | **Six of the ten taggable cadence concepts render an unlabelled bracket** — `EvadedCadence`, `AbandonedCadence`, `ReopeningHalfCadence`, `DominantArrival`, `ClosingSection`, `StandingOnTheDominant` | Small correctness fix plus an editorial call; pairs with item 8 | The parent bracket labels from the concept *alias* with **no fallback**, and those six declare none. The sub-part path in the same file already falls back `alias ?? name ?? "Part N"` on purpose — the parent path never got it. Same underlying gap as item 8: the display needs a short label and the model only reliably carries a long one; worth solving once, together |

Two of these are a natural fit for this component and two are a scheduling
decision rather than a thematic one, which is worth knowing when Component 12 is
planned: **10 and 11 belong to the design pass this component already owns**
(the topbar redesign folds in F8–F13 and M5, § Scope above). **8, 9, 12 and 14** are
small and independent — they could ride any component, and 14 is a one-line
correctness fix that pairs naturally with 8. **13 is a tagging-tool
capture feature** with no relationship to user infrastructure; it sat here
because nothing else owned it. **Decided 2026-08-26: re-homed to Component
15**, where its absence actually bites — `component-15-exercises.md` already
flags it as a constraint on which concepts are cleanly exercisable, and that
component now owns *building* it, not just triaging it. Accepted cost:
`ReopeningHalfCadence` fragments tagged before 15 keep missing their
constitutive pointer.

One further item from the same triage is **not** listed above because it is
glossary work rather than tagging or chrome: the concept page's "more specific
types" renders a flat list of direct `IS_SUBTYPE_OF` children and should show
the hierarchy. It needs descendant data the concept-detail payload does not
carry — an API-shape decision plus a component rewrite. Recorded in
`phase-2-entry-backlog.md` § 3.

---

## Component 13 — Collections

**Purpose:** registered users curate named, ordered lists of fragments with
personal annotations; sharing and import make them classroom-usable.

### Scope

- CRUD: create, rename, describe, delete; explicit user-controlled ordering;
  optional per-entry annotation; optional purpose metadata (*class
  preparation*, *practice*, *research*) and free-text description.
- **Fragments only** (decided 2026-07-14) — no movements/works as entries,
  at least for now. The entry model should not preclude other entry types
  later (a `kind` discriminator costs nothing).
- Sharing: read-only shareable links (viewable anonymously) and importable
  collections.
- `PREREQUISITE_FOR`-based ordering *suggestions* are optional scope — only
  if cheap once the graph queries exist.

### Import and removal semantics (decided 2026-07-14)

- **Snapshot-copy on import:** importing copies the entries and the owner's
  annotations *as they are at import time* into a collection owned by the
  importer. No live link; later edits to the source do not propagate.
  Fragments themselves are referenced, not copied.
- **Soft-tombstone on fragment removal:** if a fragment is deleted or
  un-approved, collection entries survive, rendering "this fragment is no
  longer available" from display metadata (concept name, work/movement)
  cached on `collection_fragment` at add time. The user's annotation is
  preserved. No hard cascade from `fragment` into collections.

### Moderation surface

Shared collections (titles, descriptions, annotations) are the platform's
first user-generated public content — the Component 12 moderation tool must
be live before sharing is.

---

## Component 14 — Presentation Mode for Collections

**Purpose:** an instructor walks through a collection fragment by fragment in
class: full-screen notation, playback controls, annotations togglable.
Promoted from `extended-features.md`; a display mode over Component 13, no
new data model.

### Scope

- Full-screen route over an owned or shared collection; keyboard navigation
  (next/previous fragment); MIDI playback per slide; annotation overlay
  toggle.
- Desktop-only by design (it targets a projector).
- Build immediately after Component 13 while the collection code is warm.

---

## Component 15 — Exercises

**Purpose:** graph-driven multiple-choice identification and listening
exercises with item-level progress tracking. Agreed to precede the blog.

**Design agreed 2026-07-15 — full reference:
[`component-15-exercises.md`](component-15-exercises.md).** Summary:

- **Representation:** exercise types authored as YAML in
  `backend/seed/exercises/`, seeded into PostgreSQL (the domain-seed pattern
  applied to exercises); no authoring UI in v1.
- **Validation & activation:** Pydantic (structural) + a readiness report
  script (statistical, recomputed as fragments are approved) + an admin
  preview mode (human). Activation is per *(exercise type, concept)* pair;
  first activation is a manual admin confirmation after preview.
- **Generation:** distractors via `CONTRASTS_WITH`/sibling edges, with the
  hard invariant that a distractor is never a true tag of the shown
  fragment; rendering context is a per-type ADR-024 mode
  (`enclosing_fragment` awaits Formal Function tagging).
- **Listening:** ±2-semitone random transposition; slow-down aid after the
  first full hearing; aid usage recorded, not penalised.
- **Sessions:** fixed 8 questions, interleaved across the sibling set;
  plain-fraction + streak display over raw item-level storage;
  without-replacement cycling for repeat avoidance.
- **Data integrity:** admin preview sessions are flagged
  (`mode = 'preview'`) and excluded from all statistics, keeping testing
  usage out of future difficulty data.
- **v1 scope:** one answer family (`identify_concept`), two presentations
  (notation, listening). Localization tasks ("click the cadence arrival"),
  error detection, and the other `extended-features.md` families are
  recorded as future work. **Capture extensions moved to Track E stage E3** (2026-11-05):
  E1 removed `post_evasion_harmony` and the `harmony_object` type in favour of a
  computed lookup, and the `fragment_pointer` fields need only confirmation UI. See
  `track-e-e1-graph-revision.md`.

The `exercise_session` / `exercise_result` tables ship in Component 12
regardless, so history is recorded from the first exercise ever answered.

---

## Component 16 — Blog with Scrollytelling

**Purpose:** the publication layer — prose interleaved with playable,
Verovio-rendered fragments in a scrollytelling layout. Scrollytelling is
committed for v1 (decided 2026-07-14); its rendering risk is retired early by
the Component 10 spike.

### Scope

- **Authoring:** block-level editor (TipTap — sanitisation rules already in
  `security-model.md` § TipTap: DOMPurify before any raw render) with a
  fragment picker backed by the fragment DB. Author role required
  (see roles doc); draft → published workflow.
- **Reading:** scrollytelling layout — horizontal notation advancing in sync
  with scroll; MIDI playback with auto-scroll synchronisation. Mobile gets a
  designed vertical fallback (decision recorded during implementation).
- **Fragment embeds:** consume ADR-024 context modes (`bars`,
  `enclosing_fragment`, `previous_same_domain`) — implemented here with their
  consumer, per the backlog note.
- **Knowledge-graph linkage:** posts reference concepts via the controlled
  vocabulary; concept pages (Component 11) list posts that mention them.
- **Not in scope:** vector-store ingestion is Phase 3. Phase 2 only stores
  post content cleanly structured so that ingestion later is a batch job,
  not archaeology.
- Related deferral lands here or nearby: beat-precision play-from-position
  (`playback-coordinates.md`) if scrollytelling playback needs it.

---

## Track E — Editorial Acceleration (inserted before Component 13)

**Purpose:** raise tagging and review throughput by removing repetition, so the
editor's time goes to the cases that need judgement. Most of it is
deterministic tooling; model use is confined to critique until ADR-041 § 6's
conditions are met.

**Full roadmap:** [`track-e-editorial-acceleration.md`](track-e-editorial-acceleration.md).
Stages:

- E0 groundwork (done 2026-10-08);
- E1 graph review against Caplin (critical path);
- E2 DCML cadence-label reconciliation;
- E3 harmony-derived and expected-shape defaults (absorbs M8);
- E4 consistency checks and review triage;
- E5 passage correspondence;
- E6 model critique.

---

## Track M — Editorial-Tool Repairs & UX Debt (parallel)

Runs alongside Components 10–16; no public-launch gate, but M0 blocked
editorial work and went first (closed 2026-07-27). Sources:
`../reports/component-9-reports/issues-deferred-for-phase-2.md` and backlog §3.

**Target: the whole track is clear before Component 15 (Exercises) begins.**
The suggested slots below follow two rules: anything visible on the *public*
fragment surface (detail view, previews, counts, labels) lands by the end of
Component 11, since the glossary is what first exposes fragments to strangers;
everything else rides alongside the component it pairs with naturally.

| # | Item | Suggested slot | Notes / pointer |
|---|---|---|---|
| ~~M0~~ | ~~**Fragment editor repair** — concept, stages, harmony panel, commentary all blank on edit; effectively unusable~~ | ✅ Fixed — the editor itself in Component 10 (§ M0); its one deferred carryover, "shrinking the main bracket during edit jumps back", in Component 11 Step 12 (2026-07-27, Option 1): `StageAssignment` now separates `anchored` (set by a drag in this session — the only thing the resize clamp reads) from `confirmed` (position settled — what limbo warnings and boundary pinning read). Restored stages are confirmed but not anchored, so a stored fragment shrinks as freely as a new one. M1/M2 are unblocked | issues doc § Fragment editor; Component 10 § "Deferred within M0" |
| ~~M1~~ | ~~Editorial data fixes (harmony confirmations sweep, the per-fragment errata list)~~ | ✅ Done — Component 11 Step 13C/13D (2026-07-30). The per-fragment errata were corrected through the repaired editor and verified on real renders; the confirmation sweep closed at **465/465 in-fragment harmony events** across all six K279 and K280 movements. Two bugs surfaced and were fixed mid-sweep (288edd7): "Confirm all" fired N parallel read-modify-writes of one `events` array and lost all but the last, and manually inserted harmonies recorded no `mc`, so they vanished from the editor after Step 10's mc-scoped query. | issues doc § Editorial work; `component-11-concept-glossary.md` § 13C/13D |
| ~~M2~~ | ~~`harmony_gate` seeding + one-time confirmation sweep~~ | ✅ Done — Component 11 Step 13F (e1221aa, 2026-07-30). One `capture_extensions` entry on `Cadence`; every subtype inherits it through `IS_SUBTYPE_OF`, verified against the live graph. Seeded *after* the sweep, since the gate fires at approval time and would otherwise have made each M1 erratum un-re-approvable mid-flight. Pre-seed exposure measured at 14 of 383 fragments, **none approved**, so nothing already public was invalidated. | backlog §3; `component-11-concept-glossary.md` § 13F |
| M3 | Fragment edit/lifecycle UI (post-approval flow) | During 13 | backlog §3 |
| ~~M4~~ | ~~Review-queue UX: scroll-to-fragment on select; back button returns to queue; evaded/abandoned cadence naming~~ | ✅ **Landed — Component 12 Steps 15 + 18 (2026-09-05/06), `173ffd2`, `5b310e1`.** The naming half was not a naming bug: six concepts carried no alias and every label site read `aliases[0]`, so the fix was coined aliases plus a fallback to the concept name | issues doc § Revision workflow |
| M5 | Bracket redesign (square handles, edited-vs-rest differentiation, collision/label overlap) — needs design thinking first | With Component 12's design-system work (topbar / DESIGN.md addendum) — one design pass | issues doc § Score. **Done 2026-09-01 (Step 14).** All four asks traced to one cause — four surfaces each carrying a private copy of the vertical geometry — so the **vertical half of the bracket-geometry unification was pulled forward** from the backlog; the horizontal half stays there. End treatment now encodes editability (serif = committed, gradient = editable); labels always sit on the far side of their bracket from the staff and stagger only where they collide. Exploration: [`../reports/component-12-reports/m5-bracket-redesign-exploration.md`](../reports/component-12-reports/m5-bracket-redesign-exploration.md) |
| ~~M6~~ | ~~Info sidebar fixes: property order, harmony sliced to fragment range, local-key convention, stage properties missing, wrong key/meter in summary~~ | ✅ Fixed — Component 11 Step 10. The "possibly a real bug" was real: `summary.key`/`summary.meter` were parsed from the MEI, which encodes `<keySig sig="4f"/>` with no mode, so every fragment in the corpus was stamped "C major". Both now derive from the movement record, and `summary.meter` resolves at the fragment's own mc — which in turn exposed M18. | issues doc § Info sidebar |
| ~~M7~~ | ~~Stage-bracket overflow bug at sub-beat fragment bounds (279/ii m. 8–10)~~ | ✅ Fixed — Component 11 Step 11 (2026-07-27): the stage layout frame applied the selection's beat-precision endpoint filters at beat/sub-beat resolution only, so a beat-precise fragment whose stages fit *measure*-granularly — the normal case, since the grid follows the stage count — got whole-measure outer stages that overflowed their parent. Invariant I7 was quietly false exactly there. `buildStageSlots` now clips both endpoint slots (geometry and beat coordinates) and `prePopulateStages` pins its outer edges; stored rows repaired by `clamp_subpart_bounds.py` | issues doc § Real bugs |
| M8 | Harmony panel refinements (Grado vs Fundamental semantics, local-key prepopulation/display; "edit events outside a fragment?" question) | **Pulled into Track E, stage E3 (2026-10-08)**: the same data feeds the harmony-derived defaults. Was "during 13–14" | issues doc § Harmony panel |
| ~~M9~~ | ~~Tagging sidebar cleanup (drop "stage properties" label; fix stage ordering)~~ | ✅ **Landed — Component 12 Step 18 (2026-09-06), `5b310e1`.** Larger than "small": the ordering defect was not absent stages sorting last but cards keeping whatever order the clicks produced. `orderStageCards` imposes score position, absent stages held in place | issues doc § Tagging sidebar |
| M10 | ~~G1 beat-range display convention~~; pickup/partial-bar beat numbering; caret at repeat barlines | **Split (2026-08-26):** G1 in Component 12 (plan Step 20); pickup numbering (ADR-005-adjacent design work) and the caret in Component 13. ✅ **G1 landed 2026-09-11, `754c34b`** — ADR-005 § "range-label convention": the label names the first and last *included onset*, unit inferred from the endpoints' precision, so end ≥ start holds by construction. The other two remain Component 13's | backlog §3; ADR-005 |
| ~~M11~~ | ~~Concept-tree count cache staleness~~ | ✅ Fixed — Component 11 Step 8 (2026-07-25): the Redis `tree:*` cache held the whole tree response *including* `fragment_count`, invalidated only on re-seed, so counts sat up to an hour stale. The cache now holds the count-free structure (key bumped to `tree:v2:…`); approved counts are read live from PostgreSQL on every request, by the editor tree and the public glossary index alike. | issues doc § Fragment browser |
| ~~M12~~ | ~~Duplicate-`@n` display disambiguation (K331/ii "Menuetto da capo")~~ | ✅ Fixed — Component 11 Step 9 (ADR-036, 2026-07-25). The survey found Family A is **K331/ii alone** and that the volta family *does not exist* — second endings carry X-prefixed `@n`, so ADR-015 and the normalization doc both documented a convention the corpus never followed. Solved with an mc-keyed `movement_section` table naming sections from the MEI's own `<dir>`, plus `qualifyRange` as the single display convention. | backlog §3; ADR-015 amendment; ADR-036 |
| ~~M13~~ | ~~i18n surface inventory (list per type/complexity/urgency, then decide)~~ | ✅ **Landed — Component 12 Steps 19 / 19b / 19c (2026-09-06/07), `71ff536`, `f906cdb`, `54cca03`.** Went past the inventory the item asked for: Spanish content seeded and the overlay wired to the surfaces that never had it. The deferral of "full second-language machinery" is therefore itself superseded — `fragment_annotation_translation` (user prose) is the only piece still deferred | `component-12-reports/i18n-surface-inventory.md`, `…/i18n-untranslated-surfaces.md` |
| M14 | Verovio 6.2.0 upgrade — deliberate event per ADR-013, only after snapshot tests (Component 10) exist | During 14 — after snapshot tests, settled before 15/16 build on rendering | backlog §3 |
| M15 | **Normalizer advisories are not persisted** — `movement.normalization_warnings` is `null` for 52 of 54 movements after the 2026-07-05 re-ingest, so the normalizer computes advisories (51 of them for K331/ii alone) and stores none. Nothing downstream can ask "what did ingest find about this movement?" | Documented and deferred 2026-07-25 (Component 11 § 9A); slot with the next ingest/corpus work | Component 11 § Step 9A survey report |
| M16 | **`bar_start`/`bar_end` cannot represent an X-prefixed `@n`** — they are `INTEGER`, but split-measure complements (`X1`, `X2`, …) appear in 16 movements and are what *every* second volta ending in the corpus carries. A selection beginning on one has no faithful human coordinate to store. No such fragment exists today, so nothing is wrong yet | Documented and deferred 2026-07-25 (Component 11 § 9A); slot with the next selection-bounds work | Component 11 § Step 9A survey report; ADR-015 |
| ~~M18~~ | **21 of 54 movements carry a curated `meter` that contradicts their own notation.** `meter` is hand-entered per movement in `scripts/dcml_corpora/*.toml`; the MEI is the actual score. Spot-checked against the repertoire, the **MEI is right every time** and the TOML is wrong — K279/iii is 2/4 not 3/8, K281/i 2/4 not 4/4, K281/ii 3/8 not 6/8, K281/iii 2/2 not 2/4, K330/i 2/4 not 4/4, K576/i 6/8 not 4/4, and so on. Two movements with fragments are affected, so **76 fragments show a wrong meter in the sidebar and the glossary today** (69 on K279/iii, 7 on K281/i) — `fix_summary_key_meter.py` faithfully copied the wrong value in. Beat coordinates are *not* affected: the ghost layer parses the MEI, so tagging always used the true meter. Unlike `key_signature`, which the MEI genuinely cannot supply (no mode — see Component 11 Step 10), meter is fully derivable from the notation | ✅ Fixed 2026-07-27, before Component 11 Step 13. Prep now derives it (`services.mei_meter.starting_meter`) and the manifests no longer carry the field at all — a cross-check would only have converted 21 silent errors into 21 loud ones for someone to retype. `fix_movement_meter.py` repairs the movement records, `fix_summary_key_meter.py` the fragment summaries. Two further things came out of it: `summary.meter` is now resolved at the **fragment's own measure** rather than the movement's first (Francisco's point — a fragment sits in one place, and two movements change meter mid-piece), and `getMeterForMeasure` was falling back to the *global* meter rather than the running one, so every bar after a change read the opening signature. No fragment sat after a change, so that one was latent | `scripts/prepare_dcml_corpus.py`, `backend/services/mei_meter.py` |
| M17 | **3/8 is read as compound by the ghost layer and as simple by DCML — harmony labels land on the wrong beat.** Confirmed visible on **280/iii m. 15**: the harmony record is right (events on beats 1 and 3) but both labels draw on beat 1, and there are **dozens of such bars in that movement**. The ghost layer's `isCompoundMeter` is `unit == 8 && count % 3 == 0`, so 3/8 becomes one dotted-quarter beat — beat 3 does not exist for it to place a label on, and the resolution controls show the same single beat. DCML (and `ingest_analysis`, which requires `count >= 6`) reads 3/8 as three eighth-note beats. Francisco's reading: **3/8 should behave like 3/4, not like 6/8**; the deeper question is what the rule for "compound" should be, and whether one-beat time signatures should be allowed at all. Note the blast radius is wider than display: a beat coordinate written by the tagging tool in a 3/8 movement means something different from the same number in a harmony record, so any fix needs a data pass over 3/8 fragments as well as the rule change. **Scale, measured on staging 2026-07-27: one movement, K280/iii, 53 of 376 fragments.** (A first count said 122 across two movements; K279/iii only *looked* 3/8 because its curated meter is wrong — see M18. Its MEI, and so its ghost layer and its tagging, are 2/4 throughout, and its 69 fragments are unaffected.) | Francisco noted it on 280/iii; independently hit 2026-07-27 (Component 11 Step 11, writing `measure_end_beat`), which now refuses to repair sub-part bounds in a 3/8 movement rather than adjudicate the rule. **Resolved 2026-09-10 (Component 12 Step 20).** Rule: compound requires `count >= 6`, so 3/8 is three eighth-note beats — recorded as an ADR-005 amendment ("compound-meter rule"). Ghost layer, `clamp_subpart_bounds.measure_end_beat` and `ingest_analysis` now share one predicate. Verified on a render: 192 beat ghosts for 192 measures before, 522 after, and m. 15's two harmony labels separated instead of stacked on beat 1. Data pass `fix_38_beat_coordinates.py` converted the 48 K280/iii coordinate pairs (`new = 3 × old − 2`), and the clamp's 3/8 refusal came out with the dispute | Component 11 § Step 11; `ghosts.ts` `isCompoundMeter`/`beatSlotCount`, `ingest_analysis.py`, `clamp_subpart_bounds.py` `measure_end_beat` |

Still deferred beyond Phase 2 unless triggered: Component 6 music21
auto-analysis (trigger: first non-DCML corpus), multi-domain fragment filter
(trigger: second domain seeded — likely during Component 15 design),
second-language content machinery (ADR-006).

---

## Decisions Log

| Decision | Resolution | Where recorded |
|---|---|---|
| Component order | 10 foundations → 11 glossary → 12 user infra → 13 collections → 14 presentation → 15 exercises → 16 blog | this doc |
| Exercises vs blog order | Exercises first, then blog directly with scrollytelling (no non-scrollytelling blog v1) | this doc |
| Scrollytelling risk | Early horizontal rendering spike in Component 10 | this doc |
| Role model | Multi-role set; Author distinct from Editor; `require_owner_or_role()` ownership pattern | `roles-and-permissions.md` |
| Registration | Email+password (verified) + Google OAuth; invite-only launch, open with Collections; default role `registered` | `roles-and-permissions.md` |
| Route topology | `/` becomes a public landing page and the corpus browser moves to `/corpus`; the two fragment-browse surfaces collapse into one. Scheduled after Step 14, before Part 6. **Done 2026-09-04.** One `/fragments` route with the client chosen by session — the backend already keys ADR-009 § 2 on `caller_id is None`, so an editor still sees NonCommercial corpora and an anonymous reader still never does. The concept navigator runs on the public index and now serves anonymous readers too, which was the last structural reason for two surfaces. Old public URLs redirect with the query intact | `component-12-user-infrastructure.md` § Step 14b |
| Glossary fragment selection | Random 3 + shuffle; `featured_rank` documented as future override | this doc, Component 11 |
| Glossary stubs | Shown as such ("not yet covered") | this doc, Component 11 |
| Glossary definitions | Editorial revision is a per-concept gate (`definition_reviewed`) | this doc, Component 11 |
| Collection entries | Fragments only, for now | this doc, Component 13 |
| Collection import | Snapshot-copy | this doc, Component 13 |
| Fragment removal vs collections | Soft-tombstone with cached display metadata | this doc, Component 13 |
| Mobile | Supported-surface matrix; not blanket support | this doc, Component 12 |
| Topbar | Audience split: public nav + role-gated Editorial menu; part of responsive design-system work | this doc, Component 12 |
| Moderation | Minimal: report → admin queue → dismiss/unpublish | `roles-and-permissions.md` |
| Public browse scope | Fragment browse + detail public; corpus browser and whole-movement viewer stay editorial (read-only public viewer is a possible later feature) | this doc |
| Admin self-review | Existing admin bypass of self-review + threshold is kept (single-user reality); revisit when a second editor is active | `roles-and-permissions.md` § 2 |
| Track M timing | Whole track clear before Component 15; public-surface items by end of Component 11 | this doc, Track M |
| Data rights | Export + deletion designed at schema time; editorial content reassigned to system user | `roles-and-permissions.md` |
| Exercise design | Agreed 2026-07-15 — YAML-seeded types, per-pair activation gates, fixed interleaved sessions, preview-flagged testing data | `component-15-exercises.md` |
| Capture extensions (triage item 13) | Re-homed to Component 15, which owns building the two capturing types (2026-08-26) | this doc, Components 12/15; `component-12-user-infrastructure.md` |
| M17 (3/8 meter rule) | Component 12 owns rule + fix + K280/iii data pass; 3/8 behaves like 3/4 (2026-08-26) | this doc, Track M; `component-12-user-infrastructure.md` § Step 20 |
| M10 split | G1 convention in Component 12; pickup numbering + repeat-barline caret in Component 13 (2026-08-26) | this doc, Track M |
| Collection DDL timing | `collection`/`collection_fragment` created in Component 13 with their feature; FK-shaping rules recorded in 12's data-rights ADR (2026-08-26) | this doc, Components 12/13 |
| Range-label convention (G1) | A range names the first and last *included onset*; the unit is inferred from the endpoints' own precision, so end ≥ start by construction and no clamp is needed (2026-09-10) | `ADR-005` § "range-label convention"; `component-12-user-infrastructure.md` § Step 20 |
| Cross-language concept search | Search Neo4j **and** `concept_translation` and union the result for a non-English locale, rather than searching the overlay alone: concepts are seeded English-first, so a locale-only search would make every newly seeded concept unfindable rather than merely untranslated (2026-09-11) | `ADR-040`; `component-12-user-infrastructure.md` § Step 21 |
| Shell scrolling | The page shell scrolls by default; a page that wants to trap its own scrolling opts out. Forgetting now costs a scrollbar instead of silently clipping content (2026-09-11) | `component-12-user-infrastructure.md` § Step 12 |
| Track E placement | Editorial Acceleration inserted between Components 12 and 13 (E0–E4); E5–E6 may interleave with 13–14; component order 13–16 unchanged (2026-10-08) | `track-e-editorial-acceleration.md` |
| Editorial machine assistance | Permitted from Phase 2 on the editorial side only; machines propose (candidates, preselected values, flags), only human actions produce approved data; provenance at fragment and value level (2026-10-08) | `ADR-041` |
| Prose annotation policy | Prose says what the structured fields cannot; references to other passages live outside the prose (2026-10-08) | `../howto/prose-annotation-guidelines.md` |
| M8 slot | Pulled into Track E stage E3 (2026-10-08) | this doc, Track M; `track-e-editorial-acceleration.md` |
| Production launch | Postponed (2026-10-08); the planning report stays open | `../reports/production-launch-planning.md` |
| Capture extensions (successor to the 2026-08-26 row) | Moved from Component 15 to Track E stage E3; `post_evasion_harmony` computed (2026-11-05) | `track-e-e1-graph-revision.md`; `capture_extensions.md` |
| Stage presence | Optional in structure, expected in data; a stage is tagged only where its definition holds (2026-11-05) | ADR-042 |
| Public "how we analyse" page | Yes, built from the tagging guidelines, alongside the production launch (2026-11-05) | `track-e-editorial-acceleration.md` |

Per the Definition of Done, non-obvious decisions made during implementation
get ADRs; the registration/role-model migration in particular should be
recorded as an ADR when built (extending ADR-001).
