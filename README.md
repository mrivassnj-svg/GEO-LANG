# GEO-LANG

**Geometric Extensible Ontology for Language ANalysis**

A research framework for representing, classifying, and comparing programming
language implementations using a shared mathematical ontology grounded in
formal set theory, category theory, and geometric encoding.

> **Current state (v0.9 / active development):** GEO-LANG has expanded from its
> foundational pairwise comparison framework into a hierarchical classification
> system.  The corpus now covers **30 implementations** (307 automated tests).
> Average-linkage clustering over the 435-pair distance matrix reveals five
> architectural families at cut=0.73.  `IncompleteDistanceMatrix` is raised on
> any missing pair — zero-fill is explicitly rejected.  Cluster centroids exclude
> UNKNOWN/NOT_APPLICABLE dimensions and preserve graph edges.  `stable_clusters()`
> now correctly classifies NEW clusters as topology changes.  See
> [PHASES.md](PHASES.md) for phase status and [ROADMAP.md](ROADMAP.md) for
> future directions.
>
> **Analysis errata (post-review):** the 2-D PCA stress-1 is restated as 0.46 under a
> standardised scaling rule (0.53 as first published); null baselines show that
> embedding stress on this data is not distinguishable from matched random
> matrices, while the hierarchical (tree) structure is strongly supported
> (cophenetic r = 0.913 at n = 20).  The `cut=0.73` result is two multi-member
> families plus three singletons (wasmtime, ghc, swi_prolog), not five
> equal-standing families.  The n = 10 feasibility study is frozen
> ([dimensionality_investigation.md](GEO-LANG_v0_6/output/dimensionality_investigation.md));
> the n = 20 re-run is in
> [tree_analysis_n20/results.md](GEO-LANG_v0_6/output/tree_analysis_n20/results.md).

---

## Research Phases

| Phase | Objective | Status |
|-------|-----------|--------|
| [I](phases/I/README.md)   | Formal mathematical foundation | 🔵 In progress |
| [II](phases/II/README.md)  | Universal computational feature ontology | 🔵 In progress |
| [III](phases/III/README.md) | Implementation identity specification | 🔵 In progress |
| [IV](phases/IV/README.md)  | Geometric encoding and transformations | 🔵 In progress |
| [V](phases/V/README.md)   | Classification invariants and proofs | 🔵 In progress |
| [VI](phases/VI/README.md)  | Reference implementation | ✅ Terminal (v1.0 / v0.7.9) |
| [VII](phases/VII/README.md) | Experimental validation across languages | 🟢 Active |
| [VIII](phases/VIII/README.md)| Research publication and reproducible specification | 🟡 Planned |

Legend: 🟢 Active · 🔵 In progress · 🟡 Planned · ✅ Complete

---

## Quick Start

```bash
# Reference implementation (v1.0 / v0.7.9)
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
│   ├── tests/        # 307 automated tests
│   ├── data/         # Pilot corpus (30 implementations)
│   └── scripts/      # Analysis scripts (sensitivity, PCA, experiment runner)
├── geolang/          # Legacy v0.5 prototype (archived)
├── PHASES.md         # Detailed phase-by-phase status
├── ROADMAP.md        # Announced v1.0 / v2.0 / v3.0 research trajectory
└── CONTRIBUTING.md   # Contribution guide
```

---

## Corpus (30 implementations)

| Implementation | Cluster (cut=0.73) | Primary research focus |
|----------------|-------------------|------------------------|
| GCC | C1 Compiled/JIT | Multi-language compilation architecture |
| Rust (rustc) | C1 Compiled/JIT | Ownership model and zero-cost abstractions |
| Go (go_runtime) | C1 Compiled/JIT | Concurrent GC runtime, escape analysis |
| Kotlin/Native | C1 Compiled/JIT | LLVM backend, multiplatform AOT |
| MLton | C1 Compiled/JIT | Whole-program SML optimisation |
| Zig | C1 Compiled/JIT | comptime, manual memory, LLVM backend |
| Java HotSpot | C1 Compiled/JIT | Tiered AOT/JIT and managed runtime |
| OCaml | C1 Compiled/JIT | Functional + multi-core parallelism |
| GraalVM Native | C1 Compiled/JIT | Substrate VM AOT, Graal IR, virtual threads |
| V8 | C1 Compiled/JIT | Ignition bytecode + TurboFan JIT |
| Racket | C1 Compiled/JIT | Macro tower, Chez Scheme, gradual typing |
| Wasmtime | C1 Compiled/JIT | Wasm/Cranelift JIT, linear memory, WASI |
| Clang/LLVM | C1 Compiled/JIT | C/C++ frontend and LLVM IR pipeline |
| Swift (swiftc) | C1 Compiled/JIT | ARC, value semantics and SIL optimisation |
| .NET CLR (C#) | C1 Compiled/JIT | IL bytecode, tiered JIT and generational GC |
| Julia | C1 Compiled/JIT | LLVM JIT, multiple dispatch and type inference |
| Scala (Dotty/JVM) | C1 Compiled/JIT | Functional programming on the JVM |
| D (LDC) | C1 Compiled/JIT | Native code, metaprogramming, optional GC |
| Nim | C1 Compiled/JIT | Compile-to-C, ARC/ORC memory management |
| CPython | C2 Bytecode/VM | Bytecode and virtual-machine execution |
| Erlang/OTP | C2 Bytecode/VM | Actor model and fault-tolerant concurrency |
| LuaJIT | C2 Bytecode/VM | Trace JIT and embeddable scripting |
| Janet | C2 Bytecode/VM | Register-based Lisp VM, fiber coroutines |
| MicroPython | C2 Bytecode/VM | Constrained bytecode VM, fixed-heap GC |
| CRuby (MRI) | C2 Bytecode/VM | Bytecode VM, GVL and generational GC |
| PHP (Zend Engine) | C2 Bytecode/VM | Opcode VM and request lifecycle |
| R (GNU R) | C2 Bytecode/VM | Vectorised interpreter and lazy evaluation |
| Coq | Singleton | Proof assistant and dependent types |
| GHC | Singleton | Functional compilation and type systems |
| SWI-Prolog | Singleton | Logic execution, unification, and search |

**Cluster topology** at cut=0.73, n=30 (435 pairs): C1 Compiled/JIT (19), C2 Bytecode/VM (8), and singletons Coq, GHC, SWI-Prolog. Wasmtime merged into C1 at n=30; V8 and Racket moved C2 to C1. Proof, purely functional, and logic architectures remain singletons even at n=30.

> **Note on dimensionality analysis:** the stress-curve and PCA results
> published previously were computed on the original 10-implementation corpus.
> They must not be interpreted as results for the current 20-implementation
> corpus.  A fresh dimensionality analysis on all 30 implementations is planned
> as part of Phase VII stabilisation.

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
| v0.7.8 | F-CONCURRENCY pair-normalised GED replaced by Jaccard combined (node+edge universe); full metric proved Theorem 7.2; F-CONCURRENCY upgraded APPROXIMATE → EXACT; F-COMPILATION proof added; `scripts/validate_pca.py`; 280 tests |
| v0.7.9 | Proof-defect in §7.2.3 corrected (incomplete M4 derivation; Kosub 2019 cited); PCA validation results published (ρ=0.61, stress=0.53, 32% variance); expert_validation.py framing corrected (pilot set is not independent validation); MILESTONE_v0.8.md reconciled |
| post-v0.7.9 | Analysis errata only (no framework, operator, or corpus change): stress scoring standardised (PCA 2-D 0.529 → 0.458; SMACOF unchanged); null baselines and free-parameter counts; tree analysis (`scripts/tree_analysis.py`); status language reconciled |
| **v1.0** | **Terminal foundational release.** Mathematical foundations complete; 2-D PCA documented as exploratory with published distortion metrics. See [ROADMAP.md](ROADMAP.md). |
| v0.8 | Hypothesis property tests (INV-29b); synthetic sensitivity analysis; `cluster.py` hierarchy module; `stable_clusters()` topology monitor; Colab-compatible cluster analysis notebook; expert validation plan |
| **v0.9** | **Current.** Corpus expanded to 30 implementations (190 pairs); `IncompleteDistanceMatrix` replaces zero-fill; centroids exclude UNKNOWN/NOT_APPLICABLE and preserve graph edges; NEW clusters set `is_stable=False`; `mean_distance_to_members` replaces misleading `distance_to_centroid`; 23-test `test_cluster.py` suite wired into CI; 307 tests total |
| v2.0 | Future — n = 10 feasibility study frozen; first n = 20 diagnostics complete (`output/tree_analysis_n20/`); remaining: independent expert validation; version-stability entries (gcc_10, gcc_13); derivative tests with clang / PyPy / Scala; corpus expansion to 25+. See [ROADMAP.md](ROADMAP.md). |

---

## License

Research code — see [LICENSE](LICENSE) if present, otherwise contact the author.
