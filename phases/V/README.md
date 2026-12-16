# Phase V — Classification Invariants and Proofs

**Status:** 🟡 Planned

---

## Objective

Identify and formally prove invariants that any valid GEO-LANG classification
must satisfy, ensuring that the system cannot produce contradictory,
vacuously-true, or misleading similarity claims.

---

## Research Questions

1. Under what conditions is the classification of an implementation uniquely
   determined by its feature record?
2. What are the necessary and sufficient conditions for two implementations
   to be classified as *equivalent*?
3. Can the evidence-filtering rules be formalised as a type system or
   proof obligation?

---

## Target Invariants

| Invariant | Description |
|-----------|-------------|
| **Non-conflation** | High similarity score ↔ structurally similar, not coincidentally equal labels |
| **Evidence monotonicity** | Adding VERIFIED evidence cannot decrease classification confidence |
| **Projection consistency** | Similarity on a sub-projection ≤ similarity on the full projection |
| **Zero-score soundness** | Score = 0 means genuinely orthogonal, not data-absent |
| **None-score completeness** | Score = None means genuinely insufficient data, not zero |

---

## Planned Deliverables

- [ ] Formal statement and proof of each invariant above
- [ ] Counterexample corpus: synthetic records that break naive implementations
- [ ] Automated invariant checker: `geolang/invariants.py` with property tests
- [ ] Integration with the existing test suite (`tests/test_v06.py`)

---

## Connection to Implementation

The `compare.py` `score` property already upholds the None-score completeness
invariant.  The `evidence.py` `is_comparable()` method guards the
evidence-filtering rules.  Phase V makes these implicit guarantees explicit
and machine-checked.

---

## Open Questions

- Can a dependent type system (e.g. Coq extraction) generate a certified
  classifier from the GEO-LANG spec?
