# GEO-LANG v0.8 — Mathematical and Empirical Validation Milestone

**Status:** 🔵 Open  
**Created:** v0.7.7  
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

v0.7.7 acted on the first item in that list immediately: the §7.1 proof claim that
d_GRAPH is a full metric was **retracted** after formal audit revealed a concrete
counterexample to the triangle inequality (see `specs/phase_V_metric_proof.md §7.1`).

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

- [x] **Validate PCA projections against original distances (v0.7.8)**  
  Status: Complete.  
  `scripts/validate_pca.py` computes the Shepard diagram, Spearman rank
  correlation between original and projected pairwise distances, and
  Kruskal stress-1 for the 2-D projection.  
  Target: `scripts/validate_pca.py` ✓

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
5. Sensitivity analysis runs on at least 50 synthetic implementations
6. `specs/phase_VII_expert_validation.md` exists with a validation plan

---

## Related files

| File | Relevance |
|------|-----------|
| `specs/phase_V_metric_proof.md` | Main proof document; §7.1 retraction |
| `specs/phase_IV_component_spaces.md` | Component proofs to audit |
| `geolang/compare.py:_ged_undirected` | Implementation; docstring explains the caveat |
| `geolang/model.py:GeometryStatus` | Registry; F-CONCURRENCY = APPROXIMATE |
| `tests/test_invariants.py:TestGEDTriangleInequalityAdversarial` | INV-29 |
| `scripts/sensitivity_analysis.py` | OAT weight sweep |
| `scripts/plot_pca.py` | PCA projection |
| `scripts/run_experiments.py` | Reproducible runner |
