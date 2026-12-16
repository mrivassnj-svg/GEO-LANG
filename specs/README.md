# GEO-LANG — Formal Specifications

This directory contains the formal specification documents for GEO-LANG.

## Specification documents

| File | Phase | Status | Description |
|------|-------|--------|-------------|
| [`phase_I_missing_data.md`](phase_I_missing_data.md) | I | Draft v0.1 rev2 | Six data states; state-mask encoding; (D,C) pair definitions; Active-domain via mask |
| [`phase_III_identity.md`](phase_III_identity.md) | III | Draft v0.1 rev2 | Identity/incomparable-pair distinction; non-vacuous value-equivalence |
| [`phase_IV_hybrid_geometry.md`](phase_IV_hybrid_geometry.md) | IV | Draft v0.1 rev2 | Hybrid space; (D,C) pair; Conjecture 8.3 refuted pointer |
| [`phase_IV_component_spaces.md`](phase_IV_component_spaces.md) | IV | Draft v0.1 | Formal domain, encoding, distance, and proved properties per component |
| [`phase_V_metric_proof.md`](phase_V_metric_proof.md) | V | Draft v0.1 rev2 | M1/M3/M4 (shared domain) proved; Conjecture 8.3 REFUTED; (D,C) conclusion |
| [`phase_V_missing_data_counterexamples.md`](phase_V_missing_data_counterexamples.md) | V | Draft v0.1 | Concrete counterexample; (D,C) pair proposal; state-mask; non-vacuous equivalence; 13 required changes |

## Dependency order

```
phase_I_missing_data.md
        │
        ├─→ phase_III_identity.md
        │
        └─→ phase_IV_hybrid_geometry.md
                    │
                    └─→ phase_IV_component_spaces.md
                                    │
                                    └─→ phase_V_metric_proof.md
```

## Planned files

| File | Phase | Description |
|------|-------|-------------|
| `phase_I_foundation.tex` | I | LaTeX version of the formal foundation (from phase_I_missing_data.md) |
| `phase_II_ontology.md` | II | Feature ontology — dimension definitions, taxonomy governance |
| `phase_V_invariants.md` | V | Full list of testable classification invariants for `geolang/invariants.py` |
| `geolang_spec_v1.0.pdf` | VIII | Complete self-contained specification (compiled from all phases) |
| `geolang_paper.tex` | VIII | Research paper manuscript |

## Status legend

| Symbol | Meaning |
|--------|---------|
| Draft v0.1 | Written, not yet reviewed or validated against corpus |
| Review | Circulated for expert review |
| Validated | Claims checked against corpus and Phase VII results |
| Final | Incorporated into the v1.0 specification |
