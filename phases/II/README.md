# Phase II — Universal Computational Feature Ontology

**Status:** 🔵 In progress

---

## Objective

Define an exhaustive, extensible ontology of computational features that can
describe any programming language implementation without bias toward a
particular paradigm, execution model, or platform.

---

## Research Questions

1. What is the minimum set of feature dimensions that fully characterises a
   language implementation for classification purposes?
2. How can the ontology remain extensible without breaking existing encodings?
3. What canonical vocabulary governs each dimension, and how are new terms
   admitted?

---

## Current Feature Dimensions (v0.6)

| ID | Feature | Mathematical representation |
|----|---------|----------------------------|
| F-PARADIGM | Paradigm characteristics | Set |
| F-EXECUTION | Execution architecture | Categorical |
| F-TYPING | Type-system characteristics | Set / Relation |
| F-MEMORY | Memory model | Set / Relation |
| F-CONCURRENCY | Concurrency model | Graph / Relation |
| F-INTEROP | Interoperability | Relation |
| F-COMPILATION | Translation pipeline | Directed graph |
| F-CONTROL | Control mechanisms | Graph / Semantic structure |

---

## Taxonomy Governance

Each dimension has a closed canonical vocabulary defined in
`GEO-LANG_v0_6/geolang/taxonomy.py`.  Corpus entries that use unknown terms
produce validation warnings.  New terms must be consciously promoted into the
taxonomy via a pull request updating `taxonomy.py` with a justifying comment.

---

## Planned Deliverables

- [ ] Formal ontology document (OWL or structured Markdown) for all 8 dimensions
- [ ] Procedure for admitting new dimensions (Phase II extension protocol)
- [ ] Procedure for promoting new taxonomy terms (term-promotion checklist)
- [ ] Validation that the 8 dimensions cover the pilot corpus without remainder

---

## Connection to Implementation

`GEO-LANG_v0_6/geolang/taxonomy.py` — canonical term sets per dimension  
`GEO-LANG_v0_6/geolang/model.py` — `DIMENSIONS` registry and `FeatureDimension`

---

## Open Questions

- Should `F-EXECUTION` remain Categorical (single value) or become Set-valued
  (multiple execution modes — e.g. HotSpot's tiered AOT/JIT)?
- Is 8 dimensions sufficient for multi-paradigm languages (e.g. Scala, Rust)?
