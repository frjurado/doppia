# Tagging Guidelines

**Status:** adopted 2026-11-05 (Track E, stage E1). Revisit as new domains are
tagged. It covers the cadence domain only, for now.
**Applies to:** every fragment created in the tagging tool.
**See also:** `../investigations/caplin-graph-review/proposals.md` (the reasoning
and page references), `../adr/ADR-042-stage-presence.md` (stages),
`prose-annotation-guidelines.md` (what the commentary says),
`../architecture/tagging-tool-design.md` (how the tool behaves),
`../seed-drafts/cadences-design.md` (why the graph is shaped as it is)

This document is written for two readers: the editor tagging a passage, and the
reviewer, human or machine, checking the result. It says **how to tag**. Concept
definitions live in the glossary and are not repeated here. Page numbers are
Caplin, *Cadence* (2024).

---

## 1. Where a fragment begins and ends

**A cadence fragment is the cadential function, not the cadence chord.** It runs
from the start of the cadential progression to the arrival (pp. 31–33). The onset
can be retrospective: you may only know where the progression began once you have
heard it end.

**Find the end first.** It depends on the concept:

| Concept | The fragment ends |
|---|---|
| PAC, IAC, Deceptive | With the final harmony (or its substitute) |
| Half Cadence, Dominant Arrival on a final dominant | With the dominant |
| Evaded | At the end of the dominant. The event that replaces the tonic lies just after the fragment |
| Abandoned | Where the progression is given up: the end of the last genuine cadential harmony (§ 3) |
| Dominant Arrival on a terminal dominant | With the dominant. The fragment spans the last prolongational or sequential link into it |

**The end is where the progression arrives, not where the music stops** (pp. 46–48).
A half cadence arrives at the *first* arrival of the dominant through the
progression. A dominant reached earlier and prolonged does not make a new half
cadence.

---

## 2. Stages

**A stage fragment says "this stage is here".** Tag a stage only where its
definition holds. Where the stage is missing, mark it absent: for a deviation, the
missing stage is the analysis (ADR-042).

| Case | Stages |
|---|---|
| Authentic cadence | Dominant and Final Tonic expected; Initial Tonic and Pre-dominant if present |
| Deceptive | The same, with the substitute as Final Tonic |
| Evaded | Dominant expected; **no Final Tonic** |
| Half Cadence | Dominant expected; no Final Tonic exists |
| Abandoned: root-position V shifts to V6 or V6/5 | Dominant on the root-position span only |
| Abandoned: a cadential 6-4 that never reaches V | Dominant, with Cadential 6-4, on the 6-4 |
| Abandoned: the dominant arrives inverted, or none comes | **No Dominant** |
| Dominant Arrival on a final dominant (V7 ending a cadential progression) | As in a Half Cadence |
| Premature arrival on a triad ending a cadential progression | As in a Half Cadence |
| Dominant Arrival on a terminal dominant | **No stages at all** |

Stage 3 is a root-position dominant, throughout. An inverted dominant is never
this stage.

The tool leaves every stage present until you mark it absent, and a fragment may
end up with none. A stage the theory expects but you have removed is not an error:
the review checks will ask about it, and that is all.

---

## 3. Abandoned cadences

Tag both of Caplin's cases as Abandoned Cadence: the abandoned cadence with a
discernible moment of arrival, and the abandoned cadential *progression* with none
(pp. 178–187). There is no separate concept for the second, and the fragment still
exists.

The fragment ends where the progression is given up. So the event that gives it up
(the shift to an inversion, say) is not inside the fragment. It is read from the
harmony data, as with the evaded cadence.

A Cadence Function still applies. An abandoned cadence normally stands where an
authentic cadence was expected.

---

## 4. Half cadences and dominant arrivals

- **A seventh or inversion added *after* the arrival does not cancel a half
  cadence** (p. 23 n. 70). What counts is the dominant as it arrives. V on the
  downbeat and V7 on the next beat is a half cadence, unless something else argues
  against it. **A cadential 6-4 is not that V.** If the 6-4 goes straight to V7, no
  triad has arrived, and it is a Dominant Arrival (K279/ii m. 41).
- **Final or terminal?** A *final* dominant ends a cadential progression. A
  *terminal* dominant is the last harmony of a prolongational or sequential
  progression. Which one it is decides the stages (§ 2). No property records it.
- **Premature.** Before the melodic, phrase-structural and textural processes have
  run their course, even a root-position triad is a Dominant Arrival with Premature,
  not a Half Cadence. Tag the K332/i kind of case with lowered confidence: Caplin
  leaves it open (p. 194).

---

## 5. Cadence Function

Doppia gives every cadence a function, which is wider than Caplin's use. He
defines Independent and Way Station for IACs and authentic deviations only.

| Case | Tag |
|---|---|
| An IAC that ends a complete main theme (a galant habit, p. 98) | `Independent` + `ClosesMainTheme`; **the prose names the habit** |
| An internal Half Cadence or Dominant Arrival in a subordinate theme | `Independent`, with no `ThemeClosure`. It is not a way station (p. 119), even though a PAC is still to come |
| A way station that is denied: no PAC follows, or an HC follows instead | `WayStation`; **the prose says it is denied** |
| Independent or way station left open | Choose one, and lower the confidence |

A PAC is never a way station, and an HC is one only when it is a Reopened Half
Cadence (p. 128). A transition never ends with a PAC: that is a fusion (pp. 80–82).

**A PAC that does not seem to close.** If you want to call a PAC a way station, ask
whether it is a PAC at all. Root-position I with 1 in the melody can still be an
Evaded Cadence, but only if the music then goes back and tries again (the
one-more-time technique): that repetition is essential to the reading (p. 177).

- It goes back: Evaded Cadence, `WayStation`, with no Final Tonic stage. Lower the
  confidence, and argue it in the prose.
- It does not go back: it is a PAC, with `LimitedScope` if it closes only a small
  unit. A stronger PAC later on is not enough to make this one evaded.

`PhraseClosure` and `ThemeClosure` are only meaningful with `Independent`.

---

## 6. Cases that need a rule

- **Consecutive PACs.** The first closes. The second is a codetta with Limited
  Scope, unless the prose argues otherwise (pp. 44–46).
- **Reopened Half Cadence.** The earlier authentic cadence stays what it is
  morphologically, with `LimitedScope`, and the prose names the reopening
  (pp. 124–125).
- **Overhang** (galant). The first pitch of the overhang decides PAC or IAC
  (pp. 392–396).
- **IAC on scale degree 5.** Highly exceptional in this style. Consider a covered
  PAC first, and give the argument in the prose if you keep it (pp. 90–93, 219).
- **Covered.** Goes with an elided PAC. A cadence that is Covered without being
  Elided will be queried, though Caplin has an accompaniment variant.
- **Elided.** Never on an evaded cadence: its would-be arrival belongs only to what
  follows.
- **Deceptive resolution at the end of a basic idea, or after an ultimate
  dominant.** Not a Deceptive Cadence (pp. 167–169).
- **Plagal progression.** Not a cadence in this style (p. 24; pp. 146–149). Do not
  tag it as one.

---

## 7. When you are unsure

Pick the best single reading. There is one fragment and one primary concept, never
two tags for two readings.

The `confidence` field, which arrives with Track E stage E3, records how settled
the reading is. Until then, the prose carries it. Either way, a doubtful case needs
the argument (prose guidelines § 2.1): why this label and not the neighbouring one.

Caplin often declines to decide (pp. 209–222). A reading that stays open is a
finding, not a failure.
