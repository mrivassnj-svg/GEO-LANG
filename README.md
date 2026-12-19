# GEO-LANG

**Geometric Extensible Ontology for Language ANalysis**

A research framework for representing, classifying, and comparing programming
language implementations using a shared mathematical ontology grounded in
formal set theory, category theory, and geometric encoding.

> **Current state (v0.7.8):** The implementation maps language implementations
> into a typed product space `G = G_SET × G_CAT × G_REL × G_DGRAPH × G_GRAPH × G_SEM`
> using Jaccard and angular-distance operators.  Every feature value carries a
> mandatory `EvidenceState` mask (`PRESENT/UNKNOWN/NOT_APPLICABLE/CONFLICTING`).
> Unknown vocabulary terms downgrade a dimension to `UNKNOWN` and emit a structured
> `EncodingWarning` with `EncodingWarningKind` (`UNKNOWN_TERM` vs `MALFORMED_VALUE`).
> F-CONCURRENCY uses **Jaccard over the combined node+edge universe** (`set(G) = N ∪ E`)
> — a proven full metric (Theorem 7.2, `specs/phase_V_metric_proof.md §7.2`).
> The pair-normalised GED (v0.7.6–v0.7.7) was retracted after a triangle-inequality
> counterexample was found and formally documented (§7.1).
> Four remaining dimensions (`F-TYPING`, `F-MEMORY`, `F-INTEROP`, `F-CONTROL`)
> use flat-set Jaccard approximations; exact relational and semantic operators
> are planned for v0.8.

---

## Research Phases

| Phase | Objective | Status |
|-------|-----------|--------|
| [I](phases/I/README.md)   | Formal mathematical foundation | 🔵 In progress |
| [II](phases/II/README.md)  | Universal computational feature ontology | 🔵 In progress |
| [III](phases/III/README.md) | Implementation identity specification | 🔵 In progress |
| [IV](phases/IV/README.md)  | Geometric encoding and transformations | 🔵 In progress |
| [V](phases/V/README.md)   | Classification invariants and proofs | 🔵 In progress |
| [VI](phases/VI/README.md)  | Reference implementation | 🟢 Active (v0.7.8) |
| [VII](phases/VII/README.md) | Experimental validation across languages | 🟡 Planned |
| [VIII](phases/VIII/README.md)| Research publication and reproducible specification | 🟡 Planned |

Legend: 🟢 Active · 🔵 In progress · 🟡 Planned · ✅ Complete

---

## Quick Start

```bash
# Reference implementation (v0.7.8)
cd GEO-LANG_v0_6
python -m geolang.demo
python -m pytest tests/ -v
```

Requirements: Python 3.10+, no third-party runtime dependencies.
`pytest` is needed only for the test suite.

---

## Repository Layout

```
GEO-LANG/
├── phases/           # One directory per research phase
│   ├── I/            # Formal mathematical foundation
│   ├── II/           # Feature ontology
│   ├── III/          # Implementation identity
│   ├── IV/           # Geometric encoding
│   ├── V/            # Classification invariants
│   ├── VI/           # Reference implementation notes
│   ├── VII/          # Experimental validation
│   └── VIII/         # Publication and specification
├── specs/            # Formal specifications and LaTeX sources
├── data/
│   └── corpora/      # Language corpus files (JSON)
├── GEO-LANG_v0_6/    # Current reference implementation
│   ├── geolang/      # Python package
│   ├── tests/        # 280+ automated tests
│   ├── data/         # Pilot corpus (GCC, CPython, GHC, SWI-Prolog, +6)
│   └── scripts/      # Analysis scripts (sensitivity, PCA, experiment runner)
├── geolang/          # Legacy v0.5 prototype (archived)
├── PHASES.md         # Detailed phase-by-phase status
└── CONTRIBUTING.md   # Contribution guide
```

---

## Corpus (10 implementations)

| Implementation | Primary research focus |
|----------------|------------------------|
| GCC            | Multi-language compilation architecture |
| CPython        | Bytecode and virtual-machine execution |
| GHC            | Functional compilation and type systems |
| SWI-Prolog     | Logic execution, unification, and search |
| LuaJIT         | Trace JIT and embeddable scripting |
| Coq            | Proof assistant and dependent types |
| OCaml          | Functional + multi-core parallelism |
| Rust (rustc)   | Ownership model and zero-cost abstractions |
| Java HotSpot   | Tiered AOT/JIT and managed runtime |
| Erlang/OTP     | Actor model and fault-tolerant concurrency |

Selected pairwise similarity scores (8 dimensions, VERIFIED evidence only,
equal-weight mean — see Issue 4 notes in [PHASES.md](PHASES.md)):

| Pair | Score |
|------|-------|
| gcc / rustc | 0.443 |
| rustc / hotspot | 0.443 |
| ocaml / rustc | 0.442 |
| gcc / cpython | 0.140 |
| gcc / ghc | 0.113 |
| cpython / ghc | 0.103 |
| cpython / swi_prolog | 0.098 |
| swi_prolog / erlang_otp | 0.139 |
| gcc / swi_prolog | 0.046 |
| ghc / swi_prolog | 0.046 |
| **Average (45 pairs)** | **0.196** |

Higher scores among the new implementations reflect genuine shared
architectural properties (e.g. gcc/rustc both AOT-compile to native ELF,
share C ABI and similar pipeline stages).  The ontology continues to preserve
rather than erase differences — swi_prolog/gcc scores 0.046 despite both
appearing in the same corpus.

---

## Core Invariants

1. **Evidence-first**: every stored feature value carries a mandatory `EvidenceLevel`
   (`VERIFIED`, `DERIVED`, `EMPIRICAL`, `INFERRED`, `UNKNOWN`, `NOT_APPLICABLE`, `CONFLICTING`).
2. **No silent zeros**: when no dimensions are comparable the aggregate score is `None`,
   never `0`.
3. **INFERRED excluded by default**: provisional values are excluded from pairwise
   comparisons unless explicitly unlocked with `include_inferred=True`.
4. **Canonical vocabulary**: each dimension has a closed term taxonomy;
   unknown terms produce a validation warning, never a silent acceptance.

---

## Versioning

| Version | Notes |
|---------|-------|
| v0.5 | Initial prototype — basic feature records, no evidence system |
| v0.6 | Evidence system, 10-implementation corpus, Jaccard/graph similarity, 174 tests |
| v0.7 | (D,C) pair output; similarity/distance inversion fixed; `embed.py` functional (`EncodedRecord`, `StateMask`); unified Jaccard/angular-distance operators; Conjecture 8.3 refuted |
| v0.7.1 | cross-validated D_comparison == D_embedding; CONFLICTING state mask; 27→33 invariant tests (INV-1–INV-14) |
| v0.7.2 | `_angular_distance` replaces `_cosine_similarity`; F-COMPILATION self-distance bug fixed; 206 tests |
| v0.7.3 | Validation integrity: unknown terms downgrade mask + emit diagnostics; edge endpoint validation; empirical domain enforcement; coordinate schema check; finite-weight guard; 222 tests (INV-1–INV-19) |
| v0.7.4 | Domain completeness (all coordinates required, partial → None); EncodingWarning diagnostic report; unit compatibility check; GeometryStatus annotations (EXACT/APPROXIMATE per dim); fallback mode documented as non-metric; 238 tests (INV-1–INV-24) |
| v0.7.5 | Projection preserves coordinate_schema + encoding_warnings; method protocol compatibility in `_angular_distance`; 246 tests (INV-1–INV-26) |
| v0.7.6 | F-CONCURRENCY: `ConcurrencyGraph` + normalised GED; `EncodingWarningKind` (UNKNOWN_TERM vs MALFORMED_VALUE); `_angular_distance` non-metric warning; sensitivity analysis; PCA plot; experiment runner; JSON Schema; 276 tests (INV-1–INV-28) |
| v0.7.7 | GED full-metric claim retracted after formal audit: pair-normalised GED violates triangle ineq. for size-mismatched graphs; `GeometryStatus` for F-CONCURRENCY reverted to APPROXIMATE; adversarial INV-29 tests (violation pinned + corpus-empirical pass); `MILESTONE_v0.8.md`; 280 tests (INV-1–INV-29) |
| **v0.7.8** | **Active** — F-CONCURRENCY pair-normalised GED replaced by Jaccard combined (node+edge universe); full metric proved Theorem 7.2 (`specs/phase_V_metric_proof.md §7.2`); F-CONCURRENCY upgraded APPROXIMATE → EXACT; `encode_concurrency` uses upper-triangle adjacency; INV-29 updated (history + resolution + corpus proof); F-COMPILATION convex-combination proof added; `scripts/validate_pca.py` (Shepard + Spearman); `scripts/expert_validation.py` (pilot judgments); 280 tests |
| v0.8 | Planned — `hypothesis`-based triangle ineq. property tests; synthetic sensitivity analysis; `specs/phase_VII_expert_validation.md` |

---

## License

Research code — see [LICENSE](LICENSE) if present, otherwise contact the author.
