# GEO-LANG — Research Phase Status

This document is the single source of truth for phase status.
Update it in the same commit that closes a phase deliverable.

---

## Overview

| Phase | Objective | Status | Lead deliverable |
|-------|-----------|--------|-----------------|
| I | Formal mathematical foundation | 🔵 In progress | `specs/phase_I_foundation.tex` |
| II | Universal computational feature ontology | 🔵 In progress | `taxonomy.py` + ontology doc |
| III | Implementation identity specification | 🔵 In progress | JSON Schema for `FeatureRecord` |
| IV | Geometric encoding and transformations | 🟡 Planned | `geolang/embed.py` |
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

**Status:** 🟡 Planned  
**Directory:** `phases/IV/`

Deliverables:
- [ ] Formal definition of `φ : I → 𝔽`
- [ ] `geolang/embed.py` — numerical encoding
- [ ] 2-D PCA/UMAP projection of pilot corpus
- [ ] Distance metric comparison

---

## Phase V — Classification Invariants and Proofs

**Status:** 🟡 Planned  
**Directory:** `phases/V/`

Deliverables:
- [ ] Formal proof of non-conflation, evidence-monotonicity, projection-consistency
- [ ] `geolang/invariants.py` with property-based tests
- [ ] Counterexample corpus

---

## Phase VI — Reference Implementation

**Status:** 🟢 Active (v0.6)  
**Directory:** `GEO-LANG_v0_6/`

Deliverables:
- [x] Evidence system (7 levels)
- [x] 8 dimensions, closed taxonomies
- [x] Pairwise Jaccard + graph similarity
- [x] Corpus validation and evidence audit
- [x] 37 automated tests
- [ ] `geolang/embed.py` (Phase IV)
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
