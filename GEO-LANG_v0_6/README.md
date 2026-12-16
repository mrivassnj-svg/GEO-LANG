# GEO-LANG v0.6

**Geometric Extensible Ontology for Language ANalysis — version 0.6**

> **Scope note:** v0.6 computes feature similarity via Jaccard and cosine
> operators.  A formal geometric embedding (`φ : I → G`), proven distance
> metric, and geometric transformations are deferred to v0.7 (Phase IV).

---

## Overview

GEO-LANG is a research framework for representing and comparing programming
language implementations using a shared mathematical ontology.  Version 0.6
introduces an explicit **evidence system** that tags every stored feature value
with the quality of its provenance, preventing the framework from generating
misleading similarity claims from unverified assumptions.

---

## Corpus (10 implementations)

| Implementation | Primary research focus |
|---|---|
| GCC | Multi-language compilation architecture |
| CPython | Bytecode and virtual-machine execution |
| GHC | Functional compilation and type systems |
| SWI-Prolog | Logic execution, unification, and search |
| LuaJIT | Trace JIT and embeddable scripting |
| Coq | Proof assistant and dependent types |
| OCaml | Functional + multi-core parallelism |
| Rust (rustc) | Ownership model and zero-cost abstractions |
| Java HotSpot | Tiered AOT/JIT and managed runtime |
| Erlang/OTP | Actor model and fault-tolerant concurrency |

---

## Feature registry (8 dimensions)

| ID | Feature | Mathematical representation |
|---|---|---|
| F-PARADIGM | Paradigm characteristics | Set |
| F-EXECUTION | Execution architecture | Categorical |
| F-TYPING | Type-system characteristics | Set / Relation |
| F-MEMORY | Memory model | Set / Relation |
| F-CONCURRENCY | Concurrency model | Graph / Relation |
| F-INTEROP | Interoperability | Relation |
| F-COMPILATION | Translation pipeline | Directed graph |
| F-CONTROL | Control mechanisms | Graph / Semantic structure |

---

## Evidence system

Every feature value is wrapped in an `Annotated` container that carries a
mandatory `EvidenceLevel`:

| Level | Meaning | Comparable by default? |
|---|---|---|
| `VERIFIED` | Supported by an authoritative source | ✓ |
| `DERIVED` | Obtained through a documented derivation | ✓ |
| `EMPIRICAL` | Supported by experimental measurements | ✓ |
| `INFERRED` | Provisional interpretation | **✗** (opt-in only) |
| `UNKNOWN` | Insufficient evidence (never means zero) | ✗ |
| `NOT_APPLICABLE` | Feature does not apply | ✗ |
| `CONFLICTING` | Sources or observations disagree | ✗ |

**Key invariant:** `INFERRED` values are excluded from default pairwise
comparisons.  Pass `include_inferred=True` to `compare()` to override.

---

## Package structure

```
GEO-LANG_v0_6/
├── README.md
├── data/
│   └── pilot_corpus.json          # Four VERIFIED implementations
├── geolang/
│   ├── __init__.py
│   ├── evidence.py                # EvidenceLevel + Annotated
│   ├── model.py                   # FeatureDimension, FeatureRecord, DIMENSIONS
│   ├── corpus.py                  # Corpus, ValidationReport, EvidenceAudit
│   ├── classify.py                # DimensionProfile, ClassificationSummary
│   ├── compare.py                 # compare(), compare_all_pairs()
│   ├── export.py                  # Deterministic JSON export
│   └── demo.py                    # End-to-end demonstration
└── tests/
    └── test_v06.py                # 174 automated tests
```

---

## Quick start

```bash
# Run the demonstration
python -m geolang.demo

# Run the test suite
python -m pytest tests/test_v06.py -v
```

---

## Python API

```python
from geolang.corpus  import Corpus
from geolang.compare import compare, compare_all_pairs
from geolang.export  import export_corpus, export_comparisons

# Load and validate the pilot corpus
corpus = Corpus.load("data/pilot_corpus.json")
report = corpus.validate()          # ValidationReport
corpus.print_audit()                # Evidence level distribution

# Classify
from geolang.classify import summarise_corpus
for summary in summarise_corpus(corpus):
    summary.print_table()

# Compare (INFERRED excluded by default)
result = compare(corpus["gcc"], corpus["cpython"])
result.print_report()

# All 45 pairs (10 implementations)
all_results = compare_all_pairs(corpus)

# Export
export_corpus(corpus, "out/corpus.json")
export_comparisons(all_results, "out/comparisons.json")
```

---

## Similarity scoring

For each comparable dimension pair the per-dimension similarity is:

- **SET / SET_OR_RELATION / RELATION / GRAPH / SEMANTIC**
  Jaccard index: `|A ∩ B| / |A ∪ B|`
  *(F-CONCURRENCY and F-CONTROL use this approximation; their declared
  Graph/SemanticStructure types warrant richer operators — planned for v0.7)*

- **DIRECTED_GRAPH (F-COMPILATION)**
  `0.5 × Jaccard(nodes) + 0.5 × Jaccard(edges)` — node vocabulary and
  edge structure weighted equally

- **CATEGORICAL (F-EXECUTION)**
  Exact match: `1.0` if equal, `0.0` otherwise

- **EMPIRICAL measurements**
  Log-normalised cosine similarity over shared metric names

The aggregate score is the **equal-weight mean** over all compared dimensions.
Equal weighting is a first-order approximation; sensitivity analysis and
dimension-weight justification are planned for v0.7 (Phase IV/V).
When no dimensions are comparable the score is `None` — the framework never
substitutes `0` for missing data.

---

## Research objective (v0.6)

> Can ten materially different programming language implementations be
> represented using one extensible mathematical ontology without erasing their
> architectural differences?

Selected scores (all dimensions VERIFIED, INFERRED excluded, equal-weight mean):

| Pair | Score |
|---|---|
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

High scores reflect genuine architectural overlap (gcc/rustc: both AOT-compile
to native ELF via C ABI with similar pipeline stages).  Low scores reflect
genuine divergence.  The ontology preserves rather than erases differences.

---

## Known limitations (v0.6)

- **No geometric embedding:** similarity is computed directly over feature
  sets; a formal `φ : I → G` mapping is not yet defined (Phase IV).
- **Simplified operators for F-CONCURRENCY and F-CONTROL:** both are
  declared as Graph/SemanticStructure but use Jaccard on flat sets.
  Proper graph and semantic operators are planned for v0.7.
- **Equal dimension weighting:** the aggregate score weights all 8 dimensions
  equally; this assumption requires experimental justification (Phase V).
- **Vocabulary sensitivity:** Jaccard similarity is sensitive to term
  granularity; label normalisation is planned for v0.7.
- **F-EXECUTION coarseness:** categorical equality may be too coarse for
  implementations with multiple execution modes (e.g. tiered JIT).

---

## Requirements

- Python 3.10+
- pytest (for tests only)

No third-party runtime dependencies.

---

## Versioning

This is version **0.6**.  The earlier v0.5 archive remains available separately.
This release adds the explicit evidence system, corpus validation, evidence
auditing, scoped comparisons, and deterministic JSON export.
