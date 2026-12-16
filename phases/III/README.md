# Phase III — Implementation Identity Specification

**Status:** 🔵 In progress

---

## Objective

Define the canonical identity of a *language implementation* as a first-class
research object: what uniquely identifies it, how it is distinguished from a
*language specification*, and what metadata is required for reproducible
research claims.

---

## Research Questions

1. What is the minimal identity record for a language implementation
   (project, version, build target, ABI)?
2. How is a *language specification* distinguished from an *implementation*,
   and from an *execution configuration*?
3. What provenance information must accompany each feature claim for the
   claim to be reproducible?

---

## Identity Model (v0.6)

```
LanguageSpecification   — the normative language standard (e.g. ISO C11)
  └─ ImplementationArtifact   — a concrete build (e.g. GCC 13.2.0 x86_64)
       └─ LanguageProfile     — a configured dialect (e.g. -std=c17 -O2)
            └─ ExecutionConfiguration — a run target (Linux ELF, macOS Mach-O)
```

Each `FeatureRecord` is indexed by `impl_id` (the implementation artifact's
short identifier) and carries per-feature `Annotated` values that trace
to named sources via `provenance.py`.

---

## Planned Deliverables

- [ ] Formal identity schema (JSON Schema or Pydantic model) for
  `LanguageSpecification`, `ImplementationArtifact`, `LanguageProfile`,
  `ExecutionConfiguration`
- [ ] Provenance tracing: each feature claim links to a citable source
- [ ] Corpus entry template with all required identity fields

---

## Connection to Implementation

`GEO-LANG_v0_6/geolang/model.py` — `FeatureRecord`, `FeatureDimension`  
`GEO-LANG_v0_6/geolang/provenance.py` — `TermMapping` and source tracing  
`GEO-LANG_v0_6/data/pilot_corpus.json` — four reference identity records

---

## Open Questions

- Should `impl_id` be a URN / PURL or remain a free-form short string?
- How should forked implementations (e.g. PyPy vs CPython) be related?
