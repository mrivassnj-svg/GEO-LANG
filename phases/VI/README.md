# Phase VI — Reference Implementation

**Status:** 🟢 Active (v0.6)

---

## Objective

Provide a complete, testable, dependency-free Python reference implementation
of the GEO-LANG ontology that serves as the executable specification for all
other phases.

---

## Current Version: v0.6

The reference implementation lives in `GEO-LANG_v0_6/`.

```bash
cd GEO-LANG_v0_6
python -m geolang.demo        # end-to-end demonstration
python -m pytest tests/ -v    # 37 automated tests
```

### Package structure

| Module | Responsibility |
|--------|---------------|
| `evidence.py` | `EvidenceLevel` enum, `Annotated` container |
| `model.py` | `FeatureDimension`, `DIMENSIONS`, `FeatureRecord`, `PipelineGraph` |
| `taxonomy.py` | Canonical term sets per dimension |
| `corpus.py` | `Corpus`, `ValidationReport`, `EvidenceAudit` |
| `classify.py` | `DimensionProfile`, `ClassificationSummary` |
| `compare.py` | `compare()`, `compare_all_pairs()`, Jaccard similarity |
| `provenance.py` | `TermMapping` and source tracing |
| `export.py` | Deterministic JSON serialisation |
| `demo.py` | End-to-end demonstration script |

---

## Versioning Roadmap

| Version | Planned changes |
|---------|----------------|
| v0.6 ✅ | Evidence system, Jaccard similarity, 4-language pilot corpus |
| v0.7 | Richer `F-EXECUTION` sub-taxonomy; label normalisation across corpus |
| v0.8 | Phase IV geometric embedding (`embed.py`) |
| v1.0 | Stable API; certified invariants from Phase V |

---

## Planned Deliverables

- [x] Evidence system with 7 levels
- [x] 8-dimension feature registry with closed taxonomies
- [x] Pairwise Jaccard + graph similarity
- [x] Corpus validation and evidence audit
- [ ] `embed.py` — numerical encoding (Phase IV)
- [ ] `invariants.py` — property-based invariant tests (Phase V)
