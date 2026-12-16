# GEO-LANG

**Geometric Extensible Ontology for Language ANalysis**

A research framework for representing, classifying, and comparing programming
language implementations using a shared mathematical ontology grounded in
formal set theory, category theory, and geometric encoding.

> **Current state (v0.6):** The implementation calculates feature similarity
> using Jaccard and cosine operators over an 8-dimension ontology.
> A formal geometric embedding function (`φ : I → G`), a proven distance
> metric, and geometric transformations are planned for v0.7 (Phase IV).

---

## Research Phases

| Phase | Objective | Status |
|-------|-----------|--------|
| [I](phases/I/README.md)   | Formal mathematical foundation | 🔵 In progress |
| [II](phases/II/README.md)  | Universal computational feature ontology | 🔵 In progress |
| [III](phases/III/README.md) | Implementation identity specification | 🔵 In progress |
| [IV](phases/IV/README.md)  | Geometric encoding and transformations | 🟡 Planned |
| [V](phases/V/README.md)   | Classification invariants and proofs | 🟡 Planned |
| [VI](phases/VI/README.md)  | Reference implementation | 🟢 Active (v0.6) |
| [VII](phases/VII/README.md) | Experimental validation across languages | 🟡 Planned |
| [VIII](phases/VIII/README.md)| Research publication and reproducible specification | 🟡 Planned |

Legend: 🟢 Active · 🔵 In progress · 🟡 Planned · ✅ Complete

---

## Quick Start

```bash
# Reference implementation (v0.6)
cd GEO-LANG_v0_6
python -m geolang.demo
python -m pytest tests/test_v06.py -v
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
│   ├── tests/        # 206 automated tests
│   └── data/         # Pilot corpus (GCC, CPython, GHC, SWI-Prolog, +6)
├── geolang/          # Legacy v0.5 prototype (archived)
├── PHASES.md         # Detailed phase-by-phase status
└── CONTRIBUTING.md   # Contribution guide
```

---

## Corpus (v0.6 — 10 implementations)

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
| **v0.7** | **Active** — (D,C) pair output; similarity/distance inversion fixed; `embed.py` functional (`EncodedRecord`, `StateMask`); unified Jaccard/angular-distance operators; cross-validated D_comparison == D_embedding; CONFLICTING state mask; 33 invariant tests (INV-1–INV-14); Conjecture 8.3 refuted |
| v0.8 | Planned — dimension-specific operators (graph edit distance, semantic lattice); sensitivity analysis |

---

## License

Research code — see [LICENSE](LICENSE) if present, otherwise contact the author.
