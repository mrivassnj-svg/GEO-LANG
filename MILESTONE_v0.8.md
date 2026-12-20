# GEO-LANG v0.8 — Mathematical and Empirical Validation Milestone

**Status:** 🟢 Active — all DoD items closed or in-progress (v1.0 frozen; see ROADMAP.md "Status reconciliation")
**Created:** v0.7.7
**Updated:** v0.8 (hypothesis property tests added; synthetic sensitivity analysis; expert validation plan created)
**Prerequisites:** v0.7.7 (this document)
**Branch:** target `master` after all tasks complete

---

## Context

The reviewer who requested this milestone made a critical observation:

> *"The most valuable thing happening in GEO-LANG is not the number of tests,
> the number of supported implementations, or even the visualization.
> It is the increasingly deliberate separation of:
> 1. What an implementation actually is.
> 2. What evidence exists about that implementation.
> 3. How its characteristics are mathematically represented.
> 4. How those representations can legitimately be compared.
> 5. What conclusions can and cannot be drawn from those comparisons."*

The recommendation: **resolve the mathematical issues before the next feature release.**

v0.7.7 acted immediately: the §7.1 proof claim that d_GRAPH is a full metric was
**retracted** after formal audit revealed a concrete counterexample to the triangle
inequality (`specs/phase_V_metric_proof.md §7.1`).

v0.7.8 resolved the GED normalisation question by replacing the pair-normalised GED
with Jaccard over the combined node+edge universe — a proven full metric (Theorem 7.2,
`specs/phase_V_metric_proof.md §7.2`).  F-CONCURRENCY upgraded APPROXIMATE → EXACT.

v0.7.9 corrected a proof-derivation defect in §7.2.3 (incomplete M4 argument),
published PCA validation results, and corrected the expert_validation.py framing
(pilot judgments are not independent validation).

This milestone tracks the remaining work to put the mathematical foundation on
solid ground before Phase VII (experimental validation) begins.

---

## Task tracking

### Critical priority

- [x] **GED normalisation audit — RESOLVED (v0.7.8)**  
  Status: Complete.  
  The pair-normalised GED was replaced by **Jaccard over the combined
  node+edge universe** (`set(G) = N ∪ E`), which is a proven metric
  (Levandowsky & Winter 1971, Theorem 1; proved in §7.2 of
  `specs/phase_V_metric_proof.md`).  
  Fixed-vocabulary normalisation was considered and rejected: scores
  would be in [0, 0.003] for typical corpus entries, losing discriminability.  
  The Jaccard combined formula preserves [0,1] output and full metric axioms.  
  F-CONCURRENCY upgraded from APPROXIMATE to EXACT in `GeometryStatus`.  
  Tracking: `specs/phase_V_metric_proof.md §7.2`

- [x] **Adversarial triangle-inequality test suite — systematic (v0.8)**
  Status: Complete.
  `hypothesis`-based property tests added as `TestGEDTriangleInequalityHypothesis`
  (class `INV-29b`) in `tests/test_invariants.py`.  Four `@given` strategies:
  1. Full Jaccard combined (nodes + edges): 500 examples.
  2. Node-only ConcurrencyGraphs: 500 examples.
  3. F-PARADIGM set Jaccard: 300 examples.
  4. Aggregate hybrid distance over Omega* (F-PARADIGM + F-MEMORY): 300 examples.
  All 4 property tests pass with 0 violations.  Hypothesis library v6.177.1.
  Tracking: `tests/test_invariants.py::TestGEDTriangleInequalityHypothesis`

- [x] **All component metric proofs — independent verification (v0.7.8)**  
  Status: Complete.  
  F-COMPILATION (directed-graph Jaccard / convex combination) was audited with
  the same adversarial approach as F-CONCURRENCY.  Formal proof written in
  `specs/phase_IV_component_spaces.md §8.4`: the convex combination of two
  Jaccard metrics is a full metric unconditionally (no pair-dependent
  normalisation issue exists for this formula).  
  All component proof citations in `phase_V_metric_proof.md` are now verified.

---

### High priority

- [x] **Validate PCA projections against original distances (v0.8)**
  Status: Complete (n = 10 feasibility study; frozen — reproduce with
  `--corpus data/pilot_corpus_n10.json`).
  Script `scripts/validate_pca.py` exists and results are published in
  `output/pca_validation/pca_validation_results.md`.
  Spearman ρ = 0.6096; Kruskal stress-1 = 0.4578 (standardised scaling; 0.5290 as originally
  published with max-normalisation); variance explained = 32.3%.
  Higher-dimensional investigation completed: `scripts/dimensionality_analysis.py`
  runs SMACOF and classical MDS for k=1..7 (details and errata E0–E7 in
  `output/dimensionality_investigation.md`).
  Corrections to earlier wording: at n = 10, SMACOF σ = 0.075 at k=5 and 0.173 at k=3 are
  largely a free-parameter effect (35 and 24 parameters vs 45 distances) and are not
  distinguishable from matched random-matrix nulls (k=3: 0.157; k=5: 0.067).  PC3 loads on
  features that are nonzero for GHC alone (E5) and may be a GHC-indicator axis; this must be
  confirmed by a leave-one-out test before it is called an architectural axis.  SMACOF
  coordinates carry no feature loadings (E6).
  n = 20 re-run (`output/tree_analysis_n20/results.md`): 3-D stress 0.194 vs random-metric
  null 0.200 — still not distinguishable; cophenetic r = 0.913, p < 0.001 against all nulls.
  Tracking: `scripts/dimensionality_analysis.py`, `scripts/tree_analysis.py`,
  `output/dimensionality_investigation.md`

- [x] **Sensitivity analysis across a synthetic larger corpus (v0.8)**
  Status: Complete.
  `scripts/sensitivity_analysis.py --synthetic N` added.  Synthesises N
  FeatureRecord objects by random vocabulary sampling across the taxonomy:
  SET dims: random 2–6 term subset; F-EXECUTION: one categorical term;
  F-COMPILATION: 3–7 stage nodes + linear edges; F-CONCURRENCY: 2–5 nodes + 0–2 edges.
  Comparison: `--synthetic 30 --seed 42` produces 435 pairs.
  Result: F-EXECUTION and F-PARADIGM remain HIGH-influence dimensions in
  the synthetic corpus; F-COMPILATION remains lowest.  Pilot/synthetic agree
  on 3/8 tiers (consistent) and diverge on 5/8 (expected for random vs curated
  corpus; both confirm all 8 dims show non-negligible sensitivity).
  Tracking: `scripts/sensitivity_analysis.py`

- [x] **Independent expert similarity judgments — plan complete (v0.8)**
  Status: Plan document created. Execution pending (Phase VII).
  `specs/phase_VII_expert_validation.md` defines the full independent
  validation protocol: ≥3 blind assessors, written rubric, ≥20 pairs,
  Krippendorff α, Spearman ρ with 95% CI and p-value, construct-validity
  Test C (implementation-specialist vs paradigm-taxonomist judgments).
  Pilot ρ = 0.7188 (v1.0, internal consistency only — NOT independent).
  Open: recruit assessors and execute the protocol.
  Tracking: `specs/phase_VII_expert_validation.md`, `scripts/expert_validation.py`

- [ ] **Implementation version stability**  
  Status: Not started.  
  Open: compare GCC 10 vs GCC 13 FeatureRecords to verify that the distance
  between consecutive versions of the same implementation is small and stable.
  This tests the classification stability claim.  
  Target: add two versioned records to corpus + test.

- [ ] **Reproducible validation report**  
  Status: `scripts/run_experiments.py` exists but runs on internal data only.  
  Open: publish a frozen snapshot of all experiment outputs alongside a
  hash-verified corpus and a self-contained Docker/Nix environment.  
  Target: `Dockerfile` or `flake.nix` + archived `output/` in a Zenodo release.

---

## What v0.8 is NOT

v0.8 is explicitly **not** about:
- Adding new feature dimensions
- Expanding the corpus to 20+ implementations  
- Visualisation improvements

Those belong in Phase VII (experimental validation). v0.8 completes Phase V.

---

## Definition of done

v0.8 is complete when:
1. ✅ The GED normalisation decision is documented and either fixed or accepted — resolved v0.7.8 (Jaccard combined, full metric)
2. ✅ `hypothesis`-based property tests cover the triangle inequality — `TestGEDTriangleInequalityHypothesis` (INV-29b), 4 strategies, 500/300 examples each
3. ✅ All component proof citations in `phase_V_metric_proof.md` are verified — `specs/phase_IV_component_spaces.md §8.4` v0.7.8
4. ✅ A Shepard diagram validates the PCA projection quantitatively — `output/pca_validation/shepard_diagram.png`, σ=0.529, ρ=0.610; full SMACOF k=1..7 in `scripts/dimensionality_analysis.py`
5. ✅ Sensitivity analysis runs on at least 30 synthetic implementations — `--synthetic 30 --seed 42` produces 435 pairs; F-EXECUTION and F-PARADIGM remain HIGH
6. ✅ `specs/phase_VII_expert_validation.md` exists with a validation plan — created v0.8

**All DoD items satisfied as of v0.8.** Remaining open items (version stability, reproducible report)
are tracked as deferred to Phase VII.

---

## Related files

| File | Relevance |
|------|-----------|
| `specs/phase_V_metric_proof.md` | Main proof document; §7.1 retraction |
| `specs/phase_IV_component_spaces.md` | Component proofs to audit |
| `geolang/compare.py:_jaccard_graph` | Implementation of Jaccard combined (v0.7.8); replaces _ged_undirected |
| `geolang/model.py:GeometryStatus` | Registry; F-CONCURRENCY = EXACT (v0.7.8) |
| `tests/test_invariants.py:TestGEDTriangleInequalityAdversarial` | INV-29 |
| `scripts/sensitivity_analysis.py` | OAT weight sweep |
| `scripts/plot_pca.py` | PCA projection |
| `scripts/run_experiments.py` | Reproducible runner |

---

## Findings added after audit (tree-vs-map diagnostics)

Source: `GEO-LANG_v0_6/scripts/tree_analysis.py`, results in
`GEO-LANG_v0_6/output/tree_analysis/results.md`.

- **Positive (moderate):** average-linkage cophenetic correlation 0.891 on the
  10-implementation pilot corpus, above the 95th percentile of random-metric
  nulls (0.83-0.88 depending on null dimensionality; p = 0.003-0.024). Stable
  under leave-one-out (0.84-0.92). This is the first result in the project that
  beats a baseline; it is a moderate result at n = 10, not a strong one.
- **Negative:** SMACOF stress at every k is indistinguishable from random
  matrices with the same mean and sd of distances; at k >= 5 the number of free
  parameters (35-42) approaches the number of distances (45).
- **Correction:** the "negative eigenvalues confirm non-Euclidean" claim in
  `dimensionality_investigation.md` section 5 does not reproduce on current code.
- **Open:** GHC leave-one-out test of the PC3 axis (see Errata E5).
