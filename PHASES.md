# GEO-LANG — Research Phase Status

This document is the single source of truth for phase status.
Update it in the same commit that closes a phase deliverable.

---

## Open issues tracked here

| # | Issue | Priority | Phase | Status |
|---|-------|----------|-------|--------|
| 1 | Documentation lag (corpus count, test count) | High | — | ✅ Closed v0.7.4 |
| 2 | No geometric embedding function defined | Critical | IV | ✅ Closed v0.7 (`embed.py` functional) |
| 3 | F-CONCURRENCY uses flat-set approximation | High | IV/V | ✅ Closed v0.7.8 — `ConcurrencyGraph` + Jaccard combined (node+edge universe); full metric proved (Theorem 7.2); `GeometryStatus.EXACT`; pair-normalised GED violation documented and replaced |
| 3b | F-CONTROL / F-TYPING / F-MEMORY / F-INTEROP use flat-set approximation | High | IV/V | 🔵 Open — `GeometryStatus.APPROXIMATE` annotated; exact relational/lattice operators deferred to Phase VII+ |
| 4 | Equal dimension weighting is unjustified | High | V | ✅ Closed v0.7.6 + extended v0.8 — OAT on pilot (45 pairs) and synthetic corpus (435 pairs, --synthetic 30 --seed 42) both confirm all 8 dims show non-negligible sensitivity; equal weighting defensible; `scripts/sensitivity_analysis.py --synthetic N` |
| 9 | d_GRAPH full-metric claim incorrect | Critical | V | ✅ Closed v0.7.8 — §7.1 retracted (counterexample); §7.2 full Jaccard combined proof; INV-29 updated (history + resolution); F-CONCURRENCY upgraded APPROXIMATE → EXACT |
| 10 | Triangle inequality not property-tested | High | V | ✅ Closed v0.8 — `TestGEDTriangleInequalityHypothesis` (INV-29b): 4 hypothesis `@given` strategies, 500/300 examples each, 0 violations; `tests/test_invariants.py` |
| 11 | Synthetic sensitivity analysis missing | High | V | ✅ Closed v0.8 — `--synthetic N` mode added; 30 synthetic implementations (435 pairs) confirm pilot sensitivity findings |
| 12 | Phase VII expert validation plan absent | High | VII | ✅ Closed v0.8 — `specs/phase_VII_expert_validation.md` created: full protocol, ≥3 blind assessors, Krippendorff α, Spearman ρ with CI |
| 5 | specs/ and data/corpora/ were undocumented; __pycache__ was tracked | Medium | — | ✅ Closed v0.6 |
| 6 | Empirical variable-domain problem | Critical | V | ✅ Closed v0.7.4 (complete domain required; partial → None) |
| 7 | Encoding validation errors discarded silently | High | VI | ✅ Closed v0.7.4 (`EncodingWarning` diagnostic report) |
| 8 | Empirical unit incompatibility silently compared | High | V | ✅ Closed v0.7.4 (unit mismatch → None) |

---

## Overview

| Phase | Objective | Status | Lead deliverable |
|-------|-----------|--------|-----------------|
| I | Formal mathematical foundation | 🔵 In progress | `specs/phase_I_missing_data.md` |
| II | Universal computational feature ontology | 🔵 In progress | `taxonomy.py` + ontology doc |
| III | Implementation identity specification | 🔵 In progress | `specs/phase_III_identity.md` |
| IV | Geometric encoding and transformations | 🔵 In progress | `specs/phase_IV_component_spaces.md` |
| V | Classification invariants and proofs | 🔵 In progress | `specs/phase_V_metric_proof.md` |
| VI | Reference implementation | ✅ Terminal (v1.0 / v0.7.9) | `GEO-LANG_v0_6/` |
| VII | Experimental validation across languages | 🟡 Planned | Validation notebook |
| VIII | Research publication and reproducible specification | 🟡 Planned | `specs/geolang_paper.tex` |

---

## Phase I — Formal Mathematical Foundation

**Status:** 🔵 In progress
**Directory:** `phases/I/`

Deliverables:
- [x] `specs/phase_I_missing_data.md` — formal treatment of UNKNOWN, NOT_APPLICABLE, CONFLICTING, known-empty; NaN sentinel rule; 5 testable invariants
- [ ] `specs/phase_I_foundation.tex` — LaTeX version; category-theoretic formulation
- [ ] Formal definition of feature space as typed product (drafted informally in phase_IV_hybrid_geometry.md)
- [x] Proof that d_GRAPH (F-CONCURRENCY Jaccard combined) is a full metric — `specs/phase_V_metric_proof.md §7.2` Theorem 7.2 (v0.7.8); §7.1 counterexample for pair-normalised GED (historical, v0.7.7)
- [ ] Proof that remaining approximate components achieve full metric status (open for F-TYPING, F-MEMORY, F-INTEROP, F-CONTROL)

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
- [x] Pilot corpus: 10 implementations with VERIFIED evidence
- [x] `specs/phase_III_identity.md` — formal definitions of identical, value-equivalent, architecturally distinct; version identity rules; impl_id uniqueness constraints
- [x] JSON Schema for the full identity record — `specs/corpus_entry.schema.json` (v0.7.6)
- [ ] Corpus entry template (prose document; schema alone is not sufficient)

---

## Phase IV — Geometric Encoding and Transformations

**Status:** 🔵 In progress
**Directory:** `phases/IV/`
**Spec:** `specs/phase_IV_hybrid_geometry.md`

**Working hypothesis:** Hybrid product space
`G = G_SET × G_CAT × G_REL × G_DGRAPH × G_GRAPH × G_SEM`
with a weighted per-component distance over state-mask-evidenced dimensions.
A pure Euclidean space is insufficient because the 8 dimensions use four
incompatible mathematical types.  This hypothesis must be proved, not assumed.

Deliverables:
- [x] `geolang/embed.py` — functional: `encode_record`, `distance`, `coverage`, `project`, `make_vocabulary`, `validate_weights`, `validate_terms`
- [x] `specs/phase_IV_hybrid_geometry.md` — hybrid space specification (draft v0.1)
- [x] `OrderedVocabulary` replaces `FrozenSet` — reproducible vector coordinates
- [x] `EvidenceState` mask enum (PRESENT/UNKNOWN/NOT_APPLICABLE/CONFLICTING) — replaces NaN sentinel
- [x] `validate_weights` — raises `ValueError` for non-positive weights
- [x] `validate_terms` — raises `ValueError` for unknown terms (not silently zero)
- [x] Numerical implementation of `encode_set`, `encode_categorical`, `encode_pipeline`
- [x] `encode_record` with `EvidenceState` mask for UNKNOWN/CONFLICTING dimensions
- [x] `distance` with state-mask weighted combination (Jaccard / angular operators)
- [x] Jaccard combined (node+edge universe) for G_GRAPH (F-CONCURRENCY) — `ConcurrencyGraph` + `_jaccard_graph`; `encode_concurrency` (upper-triangle adjacency); `GeometryStatus.EXACT`; full metric Theorem 7.2 (v0.7.8)
- [x] 2-D PCA projection of 10-implementation corpus — `scripts/plot_pca.py` (v0.7.6)
- [ ] Semantic lattice design for G_SEM (F-CONTROL)
- [ ] Proof that hybrid combination satisfies pseudo-metric axioms (-> Phase V; F-CONCURRENCY proven §7.1; others open)

---

## Phase V — Classification Invariants and Proofs

**Status:** 🔵 In progress
**Directory:** `phases/V/`

Deliverables:
- [x] `specs/phase_V_metric_proof.md` — M1/M3/M4 (shared domain) proved; pseudo-metric result; Conjecture 8.3 REFUTED; d_GRAPH (pair-norm GED) ❌ §7.1 (v0.7.7); d_GRAPH (Jaccard combined) ✅ Theorem 7.2 §7.2 (v0.7.8)
- [x] `specs/phase_V_missing_data_counterexamples.md` — concrete counterexample; (D,C) pair proposal; state-mask encoding; non-vacuous value-equivalence; identity/incomparable contradiction resolved; 13-item change table
- [x] `specs/phase_IV_component_spaces.md` — metric properties proved per component
- [x] `compare.py` `ComparisonResult.coverage` — C value now returned alongside D (score)
- [x] Dimension weight sensitivity analysis — `scripts/sensitivity_analysis.py`; OAT sweep over 7 weights × 8 dims (v0.7.6)
- [x] `tests/test_invariants.py` — INV-1–INV-28: triangle inequality (Omega*), coverage, cross-validation D_comparison == D_embedding, malformed-value detection, GED edge cases (v0.7.6)
- [ ] Formal proof of non-conflation, evidence-monotonicity, projection-consistency
- [ ] Counterexample corpus for edge cases

---

## Phase VI — Reference Implementation

**Status:** ✅ Terminal (v1.0 / v0.7.9)
**Directory:** `GEO-LANG_v0_6/`

Deliverables:
- [x] Evidence system (7 levels)
- [x] 8 dimensions, closed taxonomies
- [x] Pairwise comparison with explicit approximation notes
- [x] Corpus validation and evidence audit
- [x] 174 automated tests in v0.6; 246 in v0.7.5
- [x] `compare.py` similarity/distance inversion **fixed** (`score = mean(1 - s_d)`)
- [x] `compare.py` `ComparisonResult.coverage` — C value alongside D (score)
- [x] `compare.py` `ComparisonResult.restrict_to` — coverage uses declared Omega
- [x] `geolang/embed.py` — **functional** `encode_record`, `distance`, `coverage`, `project`; `EncodedRecord`; `EvidenceState` mask enum; `coordinate_schema` on `EncodedRecord`
- [x] `geolang/taxonomy.py` — `get_vocabulary_for_dimension()`
- [x] `tests/test_invariants.py` — 246 tests (INV-1 through INV-26)
- [x] CI: `test_invariants.py` runs alongside `test_v06.py` on every push
- [x] Unknown feature terms downgrade mask to UNKNOWN (never silent zero vector)
- [x] `encode_pipeline` validates edge endpoints against vocabulary
- [x] `EmpiricalMeasurement.domain` — declared comparison axis; `_angular_distance` enforces it
- [x] `EncodedRecord.coordinate_schema` — per-dim sub-vector lengths; `distance()` enforces schema compatibility
- [x] `validate_weights` rejects non-finite weights (NaN / inf)
- [x] `EncodingWarning` diagnostic report — structured provenance for every downgraded dimension
- [x] `EmpiricalMeasurement.domain` completeness enforced — partial domain → None (not partial vector)
- [x] Empirical unit compatibility — different units on same metric name → None
- [x] `GeometryStatus` enum on `FeatureDimension` — EXACT (F-PARADIGM, F-EXECUTION, F-COMPILATION) / APPROXIMATE (F-TYPING, F-MEMORY, F-CONCURRENCY, F-INTEROP, F-CONTROL)
- [x] Fallback non-metric mode documented in `_angular_distance` and test INV-24
- [x] `project()` preserves `coordinate_schema` and `encoding_warnings` for retained dimensions
- [x] `_angular_distance` checks method protocol compatibility (different methods → None)
- [x] Dimension-specific operator for F-CONCURRENCY: Jaccard combined (node+edge universe); full metric (v0.7.8)
- [ ] Semantic lattice for F-CONTROL (deferred to v2.0 or later)
- [ ] Sensitivity analysis for dimension weights (deferred to v2.0)

See [ROADMAP.md](ROADMAP.md) for the announced research trajectory.

---

## Phase VII — Experimental Validation

**Status:** 🟢 Active
**Directory:** `phases/VII/`

**Corpus progress:** 20 implementations  ← Phase VII target reached

| impl_id | Cluster (cut=0.73) | Added in |
|---|---|---|
| gcc, cpython, ghc, swi_prolog, luajit, coq, ocaml | C1/C2/C3/C4 | Phase C baseline |
| rustc, hotspot, erlang_otp | C1/C2 | Phase D |
| v8, kotlin_native, go_runtime, mlton, zig | C1/C2 | Phase VII batch 1 |
| graalvm_native | C1 AOT Compiled | Phase VII batch 2 |
| janet, micropython, racket | C2 Bytecode/VM | Phase VII batch 2 |
| wasmtime | **C5 JIT Compiled (NEW)** | Phase VII batch 2 |

**Cluster topology (cut=0.73, 20 impls):**

| Cluster | Members |
|---|---|
| C1 AOT Compiled (10) | gcc, go_runtime, graalvm_native, hotspot, kotlin_native, mlton, ocaml, rustc, zig, coq |
| C2 Bytecode/VM (7) | cpython, erlang_otp, janet, luajit, micropython, racket, v8 |
| C3 Purely Functional (1) | ghc |
| C4 Logic/WAM (1) | swi_prolog |
| **C5 JIT Compiled (1)** | **wasmtime** ← NEW singleton at cut=0.73; merges into C1 at cut=0.78 |

**Topology events (batch 2, cut=0.73):**
- ✓ STABLE — `graalvm_native` absorbed into C1 (AOT via Substrate VM)
- ✓ STABLE — `janet`, `micropython`, `racket` absorbed into C2 (bytecode VMs)
- ⚠ NEW — `wasmtime` (Wasm/Cranelift) forms C5 singleton; linear memory model + JIT execution is sufficiently distinct from both C1 and C2 at fine granularity; merges into C1 at cut=0.78

Deliverables:
- [x] Corpus entries: rustc, V8, OCaml, Erlang/OTP, LuaJIT, Coq, HotSpot, Go (Phase C/D)
- [x] Corpus entries: kotlin_native, go_runtime, mlton, zig, v8 (Phase VII batch 1 — 15 total)
- [x] Corpus entries: graalvm_native, wasmtime, micropython, racket, janet (Phase VII batch 2 — 20 total)
- [x] Cluster topology analysis — `data/cluster_definitions.json` (20 impls, cut=0.73)
- [x] `stable_clusters()` topology monitor — `geolang/cluster.py`
- [x] `GEO-LANG_cluster_analysis.ipynb` — 13-section visual notebook (Colab-compatible)
- [x] Expert validation plan — `specs/phase_VII_expert_validation.md` (v0.8): full protocol, ≥3 blind assessors, Krippendorff α, Spearman ρ with CI, construct-validity Test C
- [ ] Independent expert validation execution (recruit assessors, collect scores, compute ρ)
- [ ] Version stability corpus entries: gcc_10, gcc_13
- [ ] Corpus expansion to 25+ implementations (stress C3 Purely Functional; add Lean/Agda for proof-cluster split test)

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
