# GEO-LANG — Research Phase Status

This document is the single source of truth for phase status.
Update it in the same commit that closes a phase deliverable.

---

## Open issues tracked here

| # | Issue | Priority | Phase |
|---|-------|----------|-------|
| 1 | Documentation lag (corpus count, test count) | High | — |
| 2 | No geometric embedding function defined | Critical | IV |
| 3 | F-CONCURRENCY / F-CONTROL use flat-set approximation | High | IV/V |
| 4 | Equal dimension weighting is unjustified | High | V |
| 5 | specs/ and data/corpora/ were undocumented; __pycache__ was tracked | Medium | — |

Issues 1, 3, 4, 5 addressed in v0.6 patch.
Issue 2 addressed by `embed.py` interface stub; full implementation deferred to v0.7.

---

## Overview

| Phase | Objective | Status | Lead deliverable |
|-------|-----------|--------|-----------------|
| I | Formal mathematical foundation | 🔵 In progress | `specs/phase_I_foundation.tex` |
| II | Universal computational feature ontology | 🔵 In progress | `taxonomy.py` + ontology doc |
| III | Implementation identity specification | 🔵 In progress | JSON Schema for `FeatureRecord` |
| IV | Geometric encoding and transformations | 🔵 In progress | `geolang/embed.py` (interface stub) |
| V | Classification invariants and proofs | 🟡 Planned | `geolang/invariants.py` |
| VI | Reference implementation | 🟢 Active (v0.6) | `GEO-LANG_v0_6/` |
| VII | Experimental validation across languages | 🟡 Planned | Validation notebook |
| VIII | Research publication and reproducible specification | 🟡 Planned | `specs/geolang_paper.tex` |

---

## Phase I — Formal Mathematical Foundation

**Status:** 🔵 In progress  
**Directory:** `phases/I/`

Deliverables:
- [ ] Formal definition of feature space `𝔽` as a typed product structure
- [ ] Proof that evidence-filtered similarity satisfies pseudo-metric axioms
- [ ] Category-theoretic formulation of encoding and projection maps
- [ ] `specs/phase_I_foundation.tex`

---

## Phase II — Universal Computational Feature Ontology

**Status:** 🔵 In progress  
**Directory:** `phases/II/`

Deliverables:
- [x] 8-dimension feature registry (`DIMENSIONS` in `model.py`)
- [x] Closed canonical term taxonomies (`taxonomy.py`)
- [ ] Formal ontology document
- [ ] Term-promotion checklist / governance procedure
- [ ] Extension protocol for new dimensions

---

## Phase III — Implementation Identity Specification

**Status:** 🔵 In progress  
**Directory:** `phases/III/`

Deliverables:
- [x] `FeatureRecord` with provenance tracing (`provenance.py`)
- [x] Pilot corpus: 4 implementations with VERIFIED evidence
- [ ] JSON Schema for the full identity record
- [ ] Corpus entry template

---

## Phase IV — Geometric Encoding and Transformations

**Status:** 🔵 In progress
**Directory:** `phases/IV/`
**Spec:** `specs/phase_IV_hybrid_geometry.md`

**Working hypothesis:** Hybrid product space
`G = G_SET × G_CAT × G_REL × G_DGRAPH × G_GRAPH × G_SEM`
with a weighted per-component distance over non-NaN (evidenced) dimensions.
A pure Euclidean space is insufficient because the 8 dimensions use four
incompatible mathematical types.  This hypothesis must be proved, not assumed.

Deliverables:
- [x] `geolang/embed.py` — typed interface stub: `encode_record`, `distance`, `project`, `make_vocabulary`, `validate_weights`, `validate_terms`
- [x] `specs/phase_IV_hybrid_geometry.md` — hybrid space specification (draft v0.1)
- [x] `OrderedVocabulary` replaces `FrozenSet` — reproducible vector coordinates
- [x] NaN sentinel for UNKNOWN dimensions — distinguishable from known-empty
- [x] `validate_weights` — raises `ValueError` for non-positive weights
- [x] `validate_terms` — raises `ValueError` for unknown terms (not silently zero)
- [ ] Numerical implementation of `encode_set`, `encode_categorical`, `encode_pipeline`
- [ ] `encode_record` with NaN sentinel for UNKNOWN dimensions
- [ ] `distance` with NaN-masked weighted combination
- [ ] Graph edit distance approximation for G_GRAPH (F-CONCURRENCY)
- [ ] Semantic lattice design for G_SEM (F-CONTROL)
- [ ] 2-D PCA/UMAP projection of 10-implementation corpus
- [ ] Proof that hybrid combination satisfies pseudo-metric axioms (-> Phase V)

---

## Phase V — Classification Invariants and Proofs

**Status:** 🟡 Planned
**Directory:** `phases/V/`

Deliverables:
- [ ] Formal proof of non-conflation, evidence-monotonicity, projection-consistency
- [ ] Proof that the hybrid product-space distance (Phase IV) satisfies pseudo-metric axioms
- [ ] Proof that the triangle inequality holds for the NaN-masked weighted combination
- [ ] Sensitivity analysis for equal vs weighted dimension scoring
- [ ] `geolang/invariants.py` with property-based tests
- [ ] Counterexample corpus

---

## Phase VI — Reference Implementation

**Status:** 🟢 Active (v0.6)
**Directory:** `GEO-LANG_v0_6/`

Deliverables:
- [x] Evidence system (7 levels)
- [x] 8 dimensions, closed taxonomies
- [x] Pairwise Jaccard + graph similarity (with explicit approximation notes)
- [x] Corpus validation and evidence audit
- [x] 174 automated tests (10 implementations)
- [x] `geolang/embed.py` — Phase IV interface stub
- [x] Optional dimension weights in `compare()` and `compare_all_pairs()`
- [ ] `geolang/embed.py` — numerical implementation (Phase IV)
- [ ] `geolang/invariants.py` (Phase V)

---

## Phase VII — Experimental Validation

**Status:** 🟡 Planned  
**Directory:** `phases/VII/`

Deliverables:
- [ ] Corpus entries: rustc, V8, OCaml, Erlang/OTP, LuaJIT, Coq, HotSpot, Go
- [ ] Validation notebook
- [ ] Stability analysis script
- [ ] Expert-review response

---

## Phase VIII — Publication and Reproducible Specification

**Status:** 🟡 Planned  
**Directory:** `phases/VIII/`

Deliverables:
- [ ] `specs/geolang_paper.tex`
- [ ] `specs/geolang_spec_v1.0.pdf`
- [ ] `scripts/reproduce_all.sh`
- [ ] Zenodo / OSF deposit

---

## Status Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | Complete — all deliverables merged |
| 🟢 | Active — work is ongoing, partial deliverables merged |
| 🔵 | In progress — work has started, nothing merged yet |
| 🟡 | Planned — not started |
| 🔴 | Blocked |
