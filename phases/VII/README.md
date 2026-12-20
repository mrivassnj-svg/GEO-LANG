# Phase VII — Experimental Validation Across Language Implementations

**Status:** 🟡 Planned  
**Prerequisites:**
- MILESTONE_v0.8.md items 2, 5, 6 closed
- Pilot corpus expanded to ≥ 20 implementations
- `specs/construct_validity.md` §6 Test C (disagreement-pair audit) complete

---

## Objective

Establish whether GEO-LANG produces *interpretable, defensible, and
practically useful* classifications — across a larger and more varied
implementation corpus, and against two distinct validation targets.

---

## Two-construct validation design

The v1.0 pilot evaluation revealed a critical distinction that must shape
all Phase VII work:

> **GEO-LANG is not measuring language-family similarity.
> It is measuring implementation-architecture similarity.
> These are two related but distinct constructs.**

Evidence: five of the largest expert-vs-GEO-LANG disagreements (gcc/rustc,
ghc/ocaml, luajit/hotspot, coq/swi_prolog, cpython/hotspot) all share the
same pattern — the pair belongs to the same *paradigm family* but differs
substantially in *implementation architecture*.  GEO-LANG consistently
scores them as more different than the paradigm taxonomy does.

This is not automatically a defect.  It may be GEO-LANG's core contribution.

Phase VII must therefore run **two separate validation streams**, one per
construct, and report their correlations separately.

| Stream | Construct measured | Reference | Validation target |
|--------|-------------------|-----------|-------------------|
| A | Language-family similarity | van Roy & Haridi 2004; Nanz & Furia 2015 | Partial convergence expected (ρ ≈ 0.70) |
| B | Implementation-architecture similarity | Independent compiler/runtime engineers | Should exceed Stream A correlation |

If Stream B ρ > Stream A ρ, GEO-LANG is validated as an implementation-
architecture instrument and the disagreements become a *contribution*.  
If Stream B ρ ≈ Stream A ρ, something other than the construct difference
is explaining the gap, and the feature encodings need re-examination.

See `specs/construct_validity.md` for the theoretical basis.

---

## Research Questions

1. Does the ontology generalise beyond the 10-implementation pilot corpus?
2. Are similarity scores stable under minor corpus variations
   (adding one implementation, changing one term)?
3. Do GEO-LANG distances correlate more strongly with
   *implementation-specialist* judgments than with paradigm-taxonomy
   distances? *(New — the construct-validity question.)*
4. Which specific architectural features drive the five pilot disagreement
   pairs? *(New — disagreement-pair audit.)*
5. Does ranking stability under weight changes hold at a larger corpus size
   (n = 20–30)?

---

## Disagreement-pair audit (prerequisite to Phase VII main run)

Before the full Phase VII protocol, the following five pairs must be
audited structurally.  For each pair, identify which GEO-LANG dimensions
drive the high distance and confirm those differences exist in the
published implementation literature.

| Pair | Expert d | GEO-LANG d | Δ | Priority |
|------|---------|-----------|---|----------|
| gcc / rustc | 0.250 | 0.557 | +0.307 | **Critical** |
| ghc / ocaml | 0.450 | 0.756 | +0.306 | **Critical** |
| luajit / hotspot | 0.500 | 0.793 | +0.293 | **Critical** |
| coq / swi_prolog | 0.750 | 0.924 | +0.174 | High |
| cpython / hotspot | 0.650 | 0.820 | +0.170 | High |

**Audit procedure:**
1. Run `scripts/expert_validation.py` and examine the per-dimension
   breakdown for each pair.
2. For each dimension with a high distance, verify that the documented
   feature differences in the corpus entries correspond to real, cited
   differences in the literature.
3. If the differences are real and cited: the high GEO-LANG distance is
   correct, and the expert taxonomy is measuring a different construct.
4. If the differences are absent or mis-encoded: fix the corpus entry.

Deliverable: `phases/VII/disagreement_audit.md` with one section per pair.

---

## Independent expert validation protocol

This protocol was first defined in `scripts/expert_validation.py`.
Phase VII must execute it.

**Requirements before citing any ρ as evidence of validity:**

1. At least **three independent assessors** who have not seen GEO-LANG scores.
2. Stream A assessors: programming-language theorists or educators familiar
   with paradigm classification.
3. Stream B assessors: compiler/runtime engineers familiar with
   implementation architecture.
4. A **written scoring rubric** for each architectural dimension judged.
5. **Blind pairwise comparisons**: assessors submit scores before seeing
   each other's or GEO-LANG rankings.
6. **Inter-rater agreement** measured (Krippendorff α or Fleiss κ ≥ 0.60).
7. **Held-out pairs** not used to tune GEO-LANG dimension weights.
8. Spearman ρ reported **with bootstrap CI** (1000 resamples) and p-value.
9. Results reported separately for Stream A and Stream B.

---

## Target corpus expansion

| Priority | Implementation | Rationale |
|----------|---------------|-----------|
| High | V8 (Node.js) | JIT + event loop; stress-tests F-EXECUTION and F-CONCURRENCY |
| High | Go (gc) | Goroutines + GC; validates F-CONCURRENCY; contrasts with Erlang/OTP |
| High | Scala (native) | JVM-hosted + native targets; bridges hotspot and compiled clusters |
| High | LLVM / Clang | Pipeline comparison with gcc; both AOT; different IR design |
| Medium | Swift (swiftc) | Ownership + ARC; architectural contrast with rustc |
| Medium | Kotlin/JVM | JVM target different from Java; F-COMPILATION comparison |
| Medium | WebAssembly (wasm) | Sandboxed ISA; architectural outlier worth characterising |
| Low | GHC (old version) | Version-stability test: GHC 8 vs GHC 9 distance should be small |

Minimum corpus size for meaningful 3-D MDS: **20 implementations**.  
The current 10 produce no clean stress-curve elbow — more intermediate
implementations are needed to reduce the apparent high-dimensionality.

---

## Validation Methodology

1. **Encode** each new implementation following the corpus entry schema
   (`specs/corpus_entry.schema.json`), VERIFIED evidence only.
2. **Disagreement-pair audit**: complete before running full validation.
3. **Collect Stream A judgments**: paradigm-taxonomy assessors, blind,
   15 new pairs selected to test the construct-validity question.
4. **Collect Stream B judgments**: compiler-engineer assessors, same pairs.
5. **Compare all GEO-LANG distances** against both judgment streams.
6. **Stability test**: add one implementation, measure ranking shift.
7. **Sensitivity replication**: OAT analysis on the expanded corpus
   (target: n ≥ 30 implementations, 435+ pairs).

---

## Planned Deliverables

- [ ] `phases/VII/disagreement_audit.md` — per-pair architectural audit (prerequisite)
- [ ] `specs/phase_VII_expert_validation.md` — full independent validation plan
- [ ] Corpus JSON files for each target implementation in `data/corpora/`
- [ ] `scripts/stability_test.py` — leave-one-out stability analysis
- [ ] `scripts/sensitivity_analysis.py --synthetic N` — extended OAT on synthetic corpus
- [ ] Expert judgment collection instrument (from `--save-judgments` output)
- [ ] `phases/VII/expert_review.md` — validation results, Stream A and B
- [ ] Revised `specs/construct_validity.md` with Phase VII evidence
- [ ] Phylogeny deliverable: Newick tree + dendrogram with bootstrap/corpus-resampling support (`scripts/tree_analysis.py` is the baseline)
- [ ] Null-baseline report for every embedding claim (random-metric and shuffled nulls; report free-parameter count)
- [ ] Derivative test: close relatives attach as short branches near their scaffold — GraalVM Native Image ↔ HotSpot (0.420, mutual nearest) already confirmed at n = 20; clang, PyPy, Scala, and a second SML/ML pair remain (note: MLton clusters with Zig, not OCaml — the construct is implementation architecture, not language lineage)

---

## Acceptance Criteria

- All 8 dimensions have at least one VERIFIED value per new implementation.
- Disagreement-pair audit complete: each high-Δ pair explained or corrected.
- Stream B ρ reported with CI and p-value; compared to Stream A ρ.
- Sensitivity analysis run on ≥ 30 implementations (45+ pairs no longer
  sole evidence base).
- Version-stability test run: GHC 8 vs GHC 9 distance < 0.10.
- No new corpus entry introduced without at least one cited source per
  VERIFIED feature value.
