# GEO-LANG v0.6

**Geometric Extensible Ontology for Language ANalysis — version 0.6**

---

## Overview

GEO-LANG is a research framework for representing and comparing programming
language implementations using a shared mathematical ontology.  Version 0.6
introduces an explicit **evidence system** that tags every stored feature value
with the quality of its provenance, preventing the framework from generating
misleading similarity claims from unverified assumptions.

---

## Pilot corpus

| Implementation | Primary research focus |
|---|---|
| GCC | Multi-language compilation architecture |
| CPython | Bytecode and virtual-machine execution |
| GHC | Functional compilation and type systems |
| SWI-Prolog | Logic execution, unification, and search |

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
    └── test_v06.py                # 37 automated tests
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

# All six pairs
all_results = compare_all_pairs(corpus)

# Export
export_corpus(corpus, "out/corpus.json")
export_comparisons(all_results, "out/comparisons.json")
```

---

## Similarity scoring

For each comparable dimension pair the per-dimension similarity is:

- **SET / SET_OR_RELATION / RELATION / DIRECTED_GRAPH / GRAPH / SEMANTIC**  
  Jaccard index: `|A ∩ B| / |A ∪ B|`

- **CATEGORICAL**  
  Exact match: `1.0` if equal, `0.0` otherwise

The aggregate score is the **mean** over all compared dimensions.  When no
dimensions are comparable the score is `None` — the framework never substitutes
`0` for missing data.

---

## Research objective (v0.6 pilot)

> Can four materially different programming language implementations be
> represented using one extensible mathematical ontology without erasing their
> architectural differences?

The pilot corpus answer (all dimensions VERIFIED, INFERRED excluded):

| Pair | Score |
|---|---|
| gcc / ghc | 0.172 |
| gcc / cpython | 0.093 |
| cpython / ghc | 0.040 |
| cpython / swi_prolog | 0.029 |
| gcc / swi_prolog | 0.000 |
| ghc / swi_prolog | 0.000 |
| **Average** | **0.056** |

The low average similarity and the zero scores for the most architecturally
distant pairs confirm that the ontology preserves rather than erases
architectural differences.  The notable exception — `gcc / ghc` scoring 1.0
on `F-EXECUTION` (both are ahead-of-time compilers) — is a **correct**
observation, not a conflation.

---

## Limitations and next steps

- The pilot corpus covers only four implementations; broader coverage is needed
  to validate universality claims.
- SET-based Jaccard similarity is sensitive to vocabulary choice; a future
  version should normalise element labels across implementations.
- `F-EXECUTION` categorical equality may be too coarse; a richer sub-taxonomy
  of execution models is planned for v0.7.
- Directed-graph structure for `F-COMPILATION` is currently represented as a
  flat list of stage names; edge relationships are not yet encoded.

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
