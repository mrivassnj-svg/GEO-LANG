# GEO-LANG — Phase VII Expert Validation Plan

**Document status:** Draft v0.1 — created v0.8 (MILESTONE_v0.8 DoD item 6)
**Phase:** VII (Experimental Validation)
**Depends on:** `specs/phase_V_metric_proof.md`, `scripts/expert_validation.py`
**Closes:** MILESTONE_v0.8.md DoD item 6 ("specs/phase_VII_expert_validation.md exists with a validation plan")

---

## 1. Purpose

This document defines the protocol for independent expert validation of GEO-LANG
pairwise architectural distances.  It answers the question:

> *Do GEO-LANG distances agree with human expert judgments about how architecturally
> similar two language implementations are?*

The validation is distinct from internal consistency testing (which is handled by
`tests/test_invariants.py`).  It tests whether GEO-LANG measures something
architecturally meaningful to domain experts who have not seen the GEO-LANG scores.

---

## 2. What was done in v1.0 (and why it is insufficient)

The v1.0 release includes `scripts/expert_validation.py` with a 15-pair
**pilot judgment set** assigned by the GEO-LANG research lead.

**Result:** Spearman ρ = 0.7188 against paradigm-taxonomy distances
(van Roy & Haridi 2004; Nanz & Furia 2015).

**Why this is not independent validation:**

1. The same person who designed the GEO-LANG similarity model also assigned
   the reference scores.  This introduces circular validation.
2. The reference scores are drawn from *paradigm-family* taxonomies, which may
   measure a different construct than *implementation-architecture* similarity.
   The v1.0 construct-validity analysis (`specs/construct_validity.md`) identifies
   five pairs where GEO-LANG systematically over-separates implementations that
   share a paradigm family but differ in implementation architecture
   (gcc/rustc, ghc/ocaml, luajit/hotspot).  This may be a contribution, not a defect.
3. 15 pairs is insufficient for reliable Spearman correlation estimation.

**Required outcome:** Execute the independent validation protocol defined below
before any ρ result can be cited as evidence of external validity.

---

## 3. Research questions

**Primary:**

RQ1 — Does GEO-LANG distance correlate with independent expert judgments of
      architectural dissimilarity?  (Criterion: Spearman ρ ≥ 0.70, p < 0.05.)

**Secondary:**

RQ2 — Does GEO-LANG distance correlate more strongly with *implementation-specialist*
      judgments than with *paradigm-taxonomy* judgments?
      (Tests the construct-validity hypothesis from `specs/construct_validity.md`.)

RQ3 — Do the five v1.0 disagreement pairs (gcc/rustc, ghc/ocaml, luajit/hotspot,
      and two others from the construct validity analysis) receive different scores
      from implementation specialists vs paradigm taxonomists?

RQ4 — Is GEO-LANG distance stable across versions of the same implementation?
      (Criterion: d(GCC 10, GCC 13) < 0.10; `specs/phase_III_identity.md` §5.)

---

## 4. Required protocol

**Before any ρ result can be cited as evidence of external validity, all six
conditions below must be satisfied.**

### 4.1 Assessor selection

- **Minimum:** 3 independent assessors.
- **Preferred:** 5 assessors (improves inter-rater reliability estimation).
- **Qualification:** Assessors must have direct experience implementing or
  maintaining at least two of the ten pilot corpus implementations (GCC, CPython,
  GHC, SWI-Prolog, LuaJIT, Coq, OCaml, rustc, Java HotSpot, Erlang/OTP).
- **Blindness:** Assessors must not have seen GEO-LANG scores or the GEO-LANG
  feature descriptions for the specific pairs being judged.

### 4.2 Written scoring rubric

Assessors receive a written rubric that defines:

1. **Comparison axis:** "How architecturally dissimilar are these two
   *implementations* (not the languages they implement)?  Focus on runtime
   architecture: execution model, memory management, type system machinery,
   concurrency primitives, and compilation pipeline."
2. **Scale:** 0–10 continuous.  0 = architecturally identical; 10 = completely
   different.
3. **Examples (anchor points):** Two known-similar implementations (e.g. GCC
   and Clang — not in corpus) as 0–1; two known-different implementations
   (e.g. CPython and GCC) as 8–10.
4. **What to exclude:** language usability, ecosystem, performance, or
   "which language is better" judgments.

### 4.3 Blind pairwise comparison

- Assessors submit scores **before** seeing each other's ratings or any
  GEO-LANG scores.
- Order of pair presentation must be randomised per assessor to prevent
  anchoring bias.
- Use `python scripts/expert_validation.py --save-judgments` to export the
  instrument JSON; distribute to assessors via a neutral channel.

### 4.4 Instrument size

- **Minimum:** 20 pairs (required for reliable Spearman ρ at ρ ≈ 0.70,
  α = 0.05, 1-β = 0.80 by power analysis).
- **Recommended:** 30–45 pairs (all pilot corpus pairs, ordered randomly).
- **Held-out pairs:** At least 5 pairs must not appear in the pilot set
  `scripts/expert_validation.py:PILOT_JUDGMENTS`.  These are used to test
  whether GEO-LANG generalises beyond the pairs used to inform its design.

The five construct-validity disagreement pairs from `specs/construct_validity.md`
**must** be included in the instrument.

### 4.5 Inter-rater agreement

Compute Krippendorff's alpha (ordinal scale) across all assessors before
correlating with GEO-LANG distances.

| Alpha | Interpretation |
|-------|---------------|
| ≥ 0.80 | Strong agreement — proceed to correlation |
| 0.60–0.80 | Moderate agreement — report with caution; analyse disagreements |
| < 0.60 | Insufficient agreement — resolve before claiming external validity |

If α < 0.60, review the rubric and re-run with clarifications before
running the GEO-LANG correlation.

### 4.6 Statistical reporting

Report all of the following:

| Statistic | Purpose |
|-----------|---------|
| Spearman ρ | Rank correlation GEO-LANG distance vs mean expert distance |
| Bootstrap 95% CI for ρ (1 000 resamples) | Precision of the ρ estimate |
| p-value (two-sided) | Statistical significance (H₀: ρ = 0) |
| Krippendorff α | Inter-rater agreement |
| Per-pair breakdown (Table) | Identify systematic disagreements |
| Dimension-wise contribution analysis | Which dimensions drive agreement/disagreement |

---

## 5. Instrument design

### 5.1 Pair selection

| Category | N pairs | Rationale |
|----------|---------|-----------|
| Compilation-focused | 4 | GCC/rustc, GCC/HotSpot, rustc/HotSpot, GCC/OCaml |
| VM/interpreter | 4 | CPython/LuaJIT, CPython/HotSpot, LuaJIT/HotSpot, CPython/Erlang |
| Logic/proof | 3 | SWI-Prolog/Coq, SWI-Prolog/GCC, Coq/GCC |
| Functional compilers | 3 | GHC/OCaml, GHC/GCC, OCaml/CPython |
| Concurrency-divergent | 3 | Erlang/GCC, Erlang/GHC, Erlang/SWI-Prolog |
| Construct-validity disagreements | 5 | gcc/rustc, ghc/ocaml, luajit/hotspot + 2 others |
| Held-out (not in PILOT_JUDGMENTS) | ≥5 | To test generalisation |
| **Total** | **~27–30** | Within the 30–45 recommended range |

### 5.2 Instrument JSON format

```json
{
  "source": "Independent assessors — Phase VII GEO-LANG validation",
  "methodology": "Blind pairwise comparison by implementation specialists. See specs/phase_VII_expert_validation.md §4.",
  "scale": "0-10 (10=architecturally identical, 0=completely different)",
  "rubric_version": "v1.0",
  "inter_rater_alpha": null,
  "pairs": [
    {
      "impl_id_a": "gcc",
      "impl_id_b": "rustc",
      "similarity": null,
      "assessor_scores": [],
      "notes": "gcc is C/Fortran/Ada AOT compiler; rustc is Rust AOT compiler"
    }
  ]
}
```

Assessors fill in `assessor_scores` (one entry per assessor) and the
mean of non-null scores is used as `similarity` for the ρ computation.

---

## 6. Construct validity analysis (RQ2 and RQ3)

The v1.0 Spearman ρ of 0.7188 was computed against *paradigm-family* distances
(van Roy & Haridi 2004), not *implementation-architecture* distances.  The five
disagreement pairs identified in `specs/construct_validity.md` share a paradigm
family but differ architecturally.

**Test C (from construct_validity.md §6):**

Hypothesis H₁: GEO-LANG distances correlate more strongly with implementation-
specialist judgments than with paradigm-taxonomy judgments for the five
disagreement pairs.

Procedure:
1. Run the full protocol (§4) with implementation specialists.
2. Run the same instrument with paradigm-taxonomy specialists (compare against
   van Roy & Haridi 2004 categories — repeat the v1.0 pilot with independent
   assessors using the paradigm axis explicitly).
3. Compare ρ_implementation vs ρ_paradigm for the five disagreement pairs.

If ρ_implementation > ρ_paradigm: GEO-LANG is measuring implementation
  architecture, and the disagreements are a contribution.
If ρ_implementation ≈ ρ_paradigm: Both constructs agree; disagreements need
  further analysis.
If ρ_implementation < ρ_paradigm: GEO-LANG may have an encoding problem.

---

## 7. Version stability validation (RQ4)

Add two versioned corpus entries to `data/pilot_corpus.json`:

| impl_id | Description |
|---------|-------------|
| gcc_10  | GCC 10.4 — same feature profile as gcc, minor tweaks |
| gcc_13  | GCC 13.3 — updated feature profile reflecting LTO improvements |

Expected: `d(gcc_10, gcc_13) < 0.10` and `d(gcc_10, gcc) ≈ 0.0`
(intra-implementation stability; from `specs/phase_III_identity.md` Def 5.1).

This tests classification stability independently of expert validation.

---

## 8. Timeline and entry criterion

This protocol is a **Phase VII prerequisite** for v2.0 (see `ROADMAP.md`).

| Milestone | Required for |
|-----------|-------------|
| Instrument designed (§5) | Before recruiting assessors |
| ≥3 assessors recruited and briefed | Before distributing instrument |
| Blind scores collected (§4.3) | Before computing ρ |
| Inter-rater α ≥ 0.60 (§4.5) | Before reporting ρ |
| ρ with CI and p-value computed (§4.6) | MILESTONE_v0.8 fully closed |
| Construct-validity Test C executed (§6) | v2.0 entry criterion |
| Version stability records added (§7) | v2.0 entry criterion |

**Entry criterion for v2.0 work:**
MILESTONE_v0.8.md DoD items 2 (hypothesis tests ✓), 5 (synthetic corpus ✓),
and 6 (this document ✓) are closed.  Items 1, 3, 4 (GED normalisation, component
proofs, Shepard diagram) were resolved in v0.7.8–v0.7.9.

---

## 9. Data management

- Raw assessor scores are stored in `data/expert_judgments/` (not committed
  until anonymised).
- Anonymised aggregate scores are committed to `data/expert_judgments/phase_VII_scores.json`.
- Results are reported in `output/expert_validation/phase_VII_results.md`.

---

## 10. References

| Citation | Relevance |
|----------|-----------|
| van Roy & Haridi (2004) *Concepts, Techniques and Models of Computer Programming* | Paradigm taxonomy used in v1.0 pilot |
| Nanz & Furia (2015) *A Comparative Study of Programming Languages in Rosetta Code*, ICSE | Empirical language comparison — alternative reference taxonomy |
| Krippendorff (2004) *Content Analysis: An Introduction to Its Methodology* | Inter-rater α definition |
| Artstein & Poesio (2008) *Inter-coder Agreement for Computational Linguistics*, CL | α computation tutorial |
| Spearman (1904) *The proof and measurement of association between two things*, AJP | Rank correlation |
| Cohen (1988) *Statistical Power Analysis for the Behavioral Sciences* | Power analysis for n=20 at ρ=0.70 |

---

## 11. Relationship to other documents

| Document | Relationship |
|----------|-------------|
| `specs/construct_validity.md` | Identifies the five disagreement pairs; defines Test C |
| `scripts/expert_validation.py` | Instrument generation, comparison logic, ρ computation |
| `MILESTONE_v0.8.md` | DoD item 6 — this document's existence closes that item |
| `ROADMAP.md` | Phase VII is a v2.0 entry criterion |
| `PHASES.md` §Phase VII | Deliverable tracking for this phase |
