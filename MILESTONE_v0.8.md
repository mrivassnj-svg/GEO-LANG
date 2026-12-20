# GEO-LANG v0.8 — Mathematical and Empirical Validation Milestone

**Status:** 🔵 Open (remains open although v1.0 is frozen; see ROADMAP.md "Status reconciliation")  
**Created:** v0.7.7
**Updated:** v0.7.9 (proof defect corrected; PCA results published; expert validation framework corrected)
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

- [-] **Adversarial triangle-inequality test suite — systematic**  
  Status: INV-29 updated in v0.7.8 to document the historical GED violation
  AND verify it is resolved by Jaccard combined (the same triple now satisfies
  the triangle inequality).  Corpus-empirical check passes.  
  Open: property-based tests using `hypothesis` with `@given` strategy for
  systematic discovery.  
  Target: `tests/test_invariants.py` INV-29 extended with `@given` strategy.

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

- [-] **Validate PCA projections against original distances**  
  Status: Script exists and runs (v0.7.8); results published in
  `output/pca_validation/pca_validation_results.md` (v0.7.9).  
  Spearman rho = 0.6096; Kruskal stress-1 = 0.4578 (standardised scaling; 0.5290 as originally
  published with max-normalisation); variance explained = 32.3%.
  Interpretation: 2-D projection is poor (rho < 0.80, stress >> 0.10);
  PCA visualisation must NOT be used to infer precise GEO-LANG distances.
  Open: determine whether higher-dimensional projection (3-D or MDS) gives
  acceptable stress, and document the principal distorted pairs.

- [ ] **Sensitivity analysis across a synthetic larger corpus**  
  Status: `scripts/sensitivity_analysis.py` runs over 10 implementations (45 pairs).  
  Open: 45 pairs is too few to generalise. Synthesise 20–30 additional
  `FeatureRecord` objects by random vocabulary sampling across the taxonomy,
  run OAT analysis, and compare with the pilot corpus result.  
  Target: `scripts/sensitivity_analysis.py --synthetic N`

- [-] **Independent expert similarity judgments**  
  Status: Pilot framework in place.  
  `scripts/expert_validation.py` implements a 15-pair pilot judgment set
  and computes Spearman correlation between GEO-LANG distances and
  published language family distances (van Roy & Haridi 2004 taxonomy).  
  Open: run on the full corpus; compare against Nanz & Furia 2015 (ICSE).  
  Target: `specs/phase_VII_expert_validation.md`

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
1. The GED normalisation decision is documented and either fixed or accepted
2. `hypothesis`-based property tests cover the triangle inequality
3. All component proof citations in `phase_V_metric_proof.md` are verified
4. A Shepard diagram validates the PCA projection quantitatively
5. Sensitivity analysis runs on at least 30 synthetic implementations (OAT analysis; generates 45+ pairs)
6. `specs/phase_VII_expert_validation.md` exists with a validation plan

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
