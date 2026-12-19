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

- [ ] **GED normalisation audit — complete**  
  Status: Partially done in v0.7.7.  
  The pair-dependent normalisation is documented as violating M4.  
  Open question: should v0.8 switch to a fixed-vocabulary normalisation
  (`GED / (|V| + |V|²)`) to achieve a true metric?  Tradeoff: scores become
  very small (3-node graph over 870-node vocabulary gives d ≈ 0.003).  
  Decision needed from research lead before implementation.  
  Tracking: `specs/phase_V_metric_proof.md §7.1`

- [ ] **Adversarial triangle-inequality test suite — systematic**  
  Status: INV-29 covers the canonical violation triple and corpus-empirical check.  
  Open: property-based tests using `hypothesis` to discover further violation
  patterns algorithmically (not just by example).  
  Target: `tests/test_invariants.py` INV-29 extended with `@given` strategy.

- [ ] **All component metric proofs — independent verification**  
  Status: M1–M4 proofs are in `specs/phase_V_metric_proof.md`.  
  Open: each proof relies on "from component_spaces.md §X.Y" citations.
  Those cited sections must be audited for the same kind of error found in §7.1.
  Target: systematically check F-COMPILATION (directed-graph Jaccard) triangle
  inequality with the same adversarial approach.

---

### High priority

- [ ] **Validate PCA projections against original distances**  
  Status: `scripts/plot_pca.py` produces a 2-D projection.  
  Open: no quantitative check that the projection preserves distance relationships.
  Requires computing Spearman correlation between pairwise distances in the
  original space and Euclidean distances in the 2-D projection (Shepard diagram).
  Target: `scripts/validate_pca.py`

- [ ] **Sensitivity analysis across a synthetic larger corpus**  
  Status: `scripts/sensitivity_analysis.py` runs over 10 implementations (45 pairs).  
  Open: 45 pairs is too few to generalise. Synthesise 20–30 additional
  `FeatureRecord` objects by random vocabulary sampling across the taxonomy,
  run OAT analysis, and compare with the pilot corpus result.  
  Target: `scripts/sensitivity_analysis.py --synthetic N`

- [ ] **Independent expert similarity judgments**  
  Status: Not started.  
  Open: GEO-LANG similarity scores for gcc/rustc, cpython/jruby, etc.
  should be compared against published architectural surveys or expert rankings.
  At minimum: compare against language family classifications from
  Nanz & Furia 2015 (ICSE) and van Roy & Haridi 2004 programming paradigm taxonomy.  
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
