# GEO-LANG

**Geometric Extensible Ontology for Language ANalysis**

A research framework for representing, classifying, and comparing programming
language implementations using a shared mathematical ontology grounded in
formal set theory, category theory, and geometric encoding.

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
│   ├── tests/        # 37 automated tests
│   └── data/         # Pilot corpus (GCC, CPython, GHC, SWI-Prolog)
├── geolang/          # Legacy v0.5 prototype (archived)
├── PHASES.md         # Detailed phase-by-phase status
└── CONTRIBUTING.md   # Contribution guide
```

---

## Pilot Corpus (v0.6)

| Implementation | Primary research focus |
|----------------|------------------------|
| GCC            | Multi-language compilation architecture |
| CPython        | Bytecode and virtual-machine execution |
| GHC            | Functional compilation and type systems |
| SWI-Prolog     | Logic execution, unification, and search |

Pilot pairwise similarity scores (8 dimensions, VERIFIED evidence only):

| Pair | Score |
|------|-------|
| gcc / ghc | 0.172 |
| gcc / cpython | 0.093 |
| cpython / ghc | 0.040 |
| cpython / swi_prolog | 0.029 |
| gcc / swi_prolog | 0.000 |
| ghc / swi_prolog | 0.000 |
| **Average** | **0.056** |

The low average confirms the ontology preserves — rather than erases —
architectural differences.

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
| v0.6 | Evidence system, corpus validation, Jaccard/graph similarity, 37 tests |
| v0.7 | Planned — richer F-EXECUTION sub-taxonomy, label normalisation |

---

## License

Research code — see [LICENSE](LICENSE) if present, otherwise contact the author.
