# GEO-LANG

**Geometric Extensible Ontology for Language ANalysis**

A research framework for representing, classifying, and comparing programming
language implementations using a shared mathematical ontology grounded in
formal set theory, category theory, and geometric encoding.

> **Current state (v0.9 / active development):** GEO-LANG has expanded from its
> foundational pairwise comparison framework into a hierarchical classification
> system.  The corpus now covers **60 implementations** (321 automated tests).
> Average-linkage clustering over the 1,770-pair distance matrix reveals two multi-member families plus three singletons at avg@0.73.  `IncompleteDistanceMatrix` is raised on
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
│   ├── tests/        # 321 automated tests
│   ├── data/         # Pilot corpus (60 implementations)
│   └── scripts/      # Analysis scripts (sensitivity, PCA, experiment runner)
├── geolang/          # Legacy v0.5 prototype (archived)
├── PHASES.md         # Detailed phase-by-phase status
├── ROADMAP.md        # Announced v1.0 / v2.0 / v3.0 research trajectory
└── CONTRIBUTING.md   # Contribution guide
```

---

## Nomenclature & Epistemic Contract

Every classification in this repo is basis-indexed, never a bare noun:

```
<runtime>@<corpus_snapshot> under <basis>/<weighting>/<missing_policy> at <linkage>@<cut> [E: <tier>]
e.g. zig@n60 under D8/J0/no-zerofill at avg@0.73 [E: single-coder]
```

- **Basis (D8):** the 8 dimensions are an authored analytical basis, not Platonic language essence. Swapping dimensions creates a new basis (D8'), not a bug in D8.
- **Weighting (J0):** flat Jaccard is a baseline symmetry assumption. Weighted (Jw) and degraded/masked (Jd) regimes are explicit experiments, not unspoken priors.
- **Cut discipline:** bare cluster counts are banned in prose. Every clade carries linkage@cut (e.g. Clade@0.73 vs Clade@0.65); the sensitivity table is a resolution ladder, not an embarrassment.
- **Provenance:** entries are `enc:single-coder` / `audit:unblinded` until independently re-encoded. Edge cases (Swift, V8, Racket, Wasmtime) are encoding sensitivity, documented as such.
- **Epistemic tiers:** L1-Schema (internal coherence, current), L2-Invariant (stable across corpus scaling n=20-60: GHC/SWI-Prolog singletons), L3-BlindConcordance (blind compiler-engineer rankings via expert_validation.py — unfulfilled external gate until published).

## Visual Results (n=60, D8/J0, avg@0.73, [E: single-coder])

![Average-linkage dendrogram, 60 implementations](GEO-LANG_v0_6/output/tree_analysis_n60/dendrogram.png)

*Reading it:* height = architectural distance at merge. GHC and SWI-Prolog merge last (left edge) — singletons at avg@0.73, stable n=20-60 (L2-Invariant). Proof languages (coq, idris2, agda, lean4, ats2) sit inside the compiled/JIT clade, not a separate family. APL/J sit inside bytecode/VM. Labels are impl_ids; full names in the corpus table below.

![Diagnostics: stress vs null baselines, eigenvalue spectrum, cophenetic null](GEO-LANG_v0_6/output/tree_analysis_n60/diagnostics.png)

*Reading it:* left — real SMACOF stress (red) beats shuffled and random-metric nulls at every k, but only reaches "good" (<0.10) at k=6-7: no low-dimensional map suffices. Centre — eigenvalue spectrum decays smoothly, no clean elbow. Right — cophenetic r = 0.87 (red line) sits far outside the random-metric null distribution: the tree structure is real, not an artifact of distance statistics. Full numbers: [tree_analysis_n60/results.md](GEO-LANG_v0_6/output/tree_analysis_n60/results.md).

## Corpus (60 implementations)

| Implementation | Cluster (cut=0.73) | Primary research focus |
|----------------|-------------------|------------------------|
| .NET CLR (C#) | C1 Compiled/JIT | IL bytecode, tiered JIT and generational GC |
| ATS2 (Postiats) | C1 Compiled/JIT | Dependent types with linear types, C target |
| Agda | C1 Compiled/JIT | Dependent types, proof assistant |
| Chapel | C1 Compiled/JIT | Partitioned global address space, HPC |
| Clang/LLVM | C1 Compiled/JIT | C/C++ frontend and LLVM IR pipeline |
| Clojure | C1 Compiled/JIT | JVM-hosted Lisp and STM |
| Coq | C1 Compiled/JIT | Dependent type theory and interactive proof assistance |
| Crystal | C1 Compiled/JIT | Ruby syntax, LLVM AOT, type inference |
| D (LDC) | C1 Compiled/JIT | Native code, metaprogramming, optional GC |
| Dart (VM/AOT) | C1 Compiled/JIT | UI language, sound null safety |
| F# (.NET) | C1 Compiled/JIT | Functional-first on CLR, type providers |
| GCC | C1 Compiled/JIT | Multi-language compilation architecture |
| GFortran | C1 Compiled/JIT | Array language, AOT compilation |
| GNAT (Ada) | C1 Compiled/JIT | AOT compilation, contracts and tasking |
| Go runtime (gc toolchain) | C1 Compiled/JIT | Goroutine-based concurrency with M:N scheduler, tricolor concurrent GC, and channels as primary synchronisation primitive |
| GraalVM Native Image | C1 Compiled/JIT | Substrate VM ahead-of-time compilation via the Graal compiler — polyglot runtime with PGO |
| Groovy (JVM) | C1 Compiled/JIT | Dynamic JVM language, metaprogramming |
| Idris 2 | C1 Compiled/JIT | Dependent types, quantitative type theory |
| Java HotSpot JVM | C1 Compiled/JIT | Tiered JIT compilation and virtual-thread concurrency on the JVM |
| Julia | C1 Compiled/JIT | LLVM JIT, multiple dispatch and type inference |
| Kotlin/Native | C1 Compiled/JIT | LLVM-backed AOT Kotlin compiler with ARC memory management and Kotlin Multiplatform native target |
| Lean 4 | C1 Compiled/JIT | Theorem prover and programming language |
| MLton | C1 Compiled/JIT | Whole-program optimising SML compiler with monomorphisation, contification, and region-inferred memory — no GC pause at runtime |
| Nim | C1 Compiled/JIT | Compile-to-C, ARC/ORC memory management |
| OCaml | C1 Compiled/JIT | Strict ML-family functional language with native and bytecode compilation |
| Objective-C (Clang) | C1 Compiled/JIT | Dynamic messaging on C runtime |
| Pony | C1 Compiled/JIT | Actor model, reference capabilities |
| Racket | C1 Compiled/JIT | Language-oriented programming platform with hygienic macro tower, JIT via Chez Scheme, and Typed Racket gradual typing |
| Rust (rustc) | C1 Compiled/JIT | Ownership-based memory safety without garbage collection |
| SBCL (Common Lisp) | C1 Compiled/JIT | Native compiler and image-based runtime |
| Scala (Dotty/JVM) | C1 Compiled/JIT | Functional programming on the JVM |
| Solidity (solc) | C1 Compiled/JIT | EVM bytecode and contract language |
| Swift (swiftc) | C1 Compiled/JIT | ARC, value semantics and SIL optimisation |
| TypeScript (tsc) | C1 Compiled/JIT | Gradual typing compiled to JavaScript |
| V8 | C1 Compiled/JIT | Multi-tier JIT engine (Ignition + Sparkplug + Maglev + TurboFan) with hidden-class object model and Orinoco concurrent GC |
| Vala | C1 Compiled/JIT | C# syntax compiled to C/GObject |
| Visual Basic .NET | C1 Compiled/JIT | BASIC lineage on CLR |
| Zig compiler | C1 Compiled/JIT | Systems language with comptime metaprogramming, explicit allocators, no hidden control flow, and no GC or runtime |
| APL (Dyalog) | C2 Bytecode/VM | Array language, tacit operators |
| AWK (gawk) | C2 Bytecode/VM | Pattern-action text processing |
| Bash | C2 Bytecode/VM | Shell interpreter and job control |
| CPython | C2 Bytecode/VM | Bytecode and virtual-machine execution |
| CRuby (MRI) | C2 Bytecode/VM | Bytecode VM, GVL and generational GC |
| Elixir (BEAM) | C2 Bytecode/VM | Actor model on Erlang VM, macros |
| Erlang/OTP (BEAM) | C2 Bytecode/VM | Actor-model concurrency, fault tolerance, and soft real-time scheduling |
| Gforth (Forth) | C2 Bytecode/VM | Stack-based threaded code |
| J | C2 Bytecode/VM | Tacit array language, rank polymorphism |
| Janet | C2 Bytecode/VM | Embeddable Lisp/scripting language with fiber-based concurrency and C-interop-first design |
| LuaJIT | C2 Bytecode/VM | Tracing JIT compilation and embeddable scripting |
| MicroPython | C2 Bytecode/VM | Minimal Python 3 bytecode interpreter for microcontrollers with arena-based memory management |
| Move | C2 Bytecode/VM | Resource-oriented smart contract language |
| PHP (Zend Engine) | C2 Bytecode/VM | Opcode VM and request lifecycle |
| Perl 5 | C2 Bytecode/VM | Opcode VM and regex engine |
| PowerShell | C2 Bytecode/VM | Object pipeline shell and scripting |
| R (GNU R) | C2 Bytecode/VM | Vectorised interpreter and lazy evaluation |
| SQLite | C2 Bytecode/VM | Embedded SQL engine, bytecode VDBE |
| Tcl | C2 Bytecode/VM | Bytecode VM, everything-is-a-string |
| GHC | Singleton | Functional compilation and type systems |
| SWI-Prolog | Singleton | Logic execution, unification, and search |
| Wasmtime | Singleton | WebAssembly runtime using Cranelift JIT compiler with WASI capability security model |

**Cluster topology** at cut=0.73, n=60 (1,770 pairs), corpus complete: C1 Compiled/JIT (38), C2 Bytecode/VM (19), singletons Wasmtime, GHC, SWI-Prolog. Proof languages (Coq, Idris 2, Agda, Lean 4, ATS2) cluster inside C1, not as a separate family. APL/J joined C2. GHC and SWI-Prolog remained singletons at every corpus size from n=20 to n=60; edge membership (V8, Racket, Wasmtime, Coq) was unstable under corpus growth.

> **Note on dimensionality analysis:** the stress-curve and PCA results
> published previously were computed on the original 10-implementation corpus.
> They must not be interpreted as results for the current 20-implementation
> corpus.  A fresh dimensionality analysis on all 60 implementations is planned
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
| **v0.9** | **Current.** Corpus expanded to 60 implementations (1,770 pairs); `IncompleteDistanceMatrix` replaces zero-fill; centroids exclude UNKNOWN/NOT_APPLICABLE and preserve graph edges; NEW clusters set `is_stable=False`; `mean_distance_to_members` replaces misleading `distance_to_centroid`; 23-test `test_cluster.py` suite wired into CI; 321 tests total |
| v2.0 | Future — n = 10 feasibility study frozen; first n = 20 diagnostics complete (`output/tree_analysis_n20/`); remaining: independent expert validation; version-stability entries (gcc_10, gcc_13); derivative tests with clang / PyPy / Scala; corpus expansion to 25+. See [ROADMAP.md](ROADMAP.md). |

---

## License

Split license: **code** under [MIT](LICENSE); **corpus data, analysis outputs, figures, and documentation** under [CC BY 4.0](LICENSE-DATA) — reuse freely, credit Michael Rivas (mrivassnj-svg) and link the license.
