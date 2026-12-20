# Phase VII — Experimental Validation Across Languages

**Status:** 🟡 Planned

---

## Objective

Validate the universality of the GEO-LANG ontology by encoding a
representative cross-section of programming language implementations and
testing that the resulting classifications and similarity scores are
*meaningful*, *stable*, and *reproducible*.

---

## Research Questions

1. Does the ontology generalise beyond the pilot corpus of 4 implementations?
2. Are similarity scores stable under minor corpus variations
   (e.g. adding one implementation, changing a term)?
3. Do classifications agree with expert-consensus categorisations from the
   literature?

---

## Target Corpus Expansion

| Priority | Implementation | Rationale |
|----------|---------------|-----------|
| High | Rust (rustc) | Ownership + no-GC; stress-tests F-MEMORY |
| High | JavaScript (V8) | JIT + event loop; stress-tests F-EXECUTION and F-CONCURRENCY |
| High | OCaml | Functional + multi-core domains; stress-tests F-PARADIGM, F-CONCURRENCY |
| Medium | Erlang/OTP | Actor model + process isolation |
| Medium | Lua / LuaJIT | Embeddable + trace JIT |
| Medium | Coq | Proof assistant; stress-tests F-TYPING, F-CONTROL |
| Low | Java (HotSpot) | Tiered JIT; validates F-EXECUTION taxonomy |
| Low | Go | Goroutines + GC; validates F-CONCURRENCY |

---

## Validation Methodology

1. **Encode** each implementation using the same taxonomy and evidence rules
2. **Classify** using `classify.py` and compare with published categorisations
3. **Compare all pairs** and inspect outlier scores (unexpected 0.0 or 1.0)
4. **Stability test** — add/remove one implementation and check score drift
5. **Expert review** — submit classification table to domain experts for
   face-validity assessment

---

## Planned Deliverables

- [ ] Corpus JSON files for each target implementation in `data/corpora/`
- [ ] Validation report Notebook (`GEO-LANG_v0_7_validation.ipynb`)
- [ ] Stability analysis script (`scripts/stability_test.py`)
- [ ] Expert-review response document in `phases/VII/expert_review.md`
- [ ] Phylogeny deliverable: Newick tree + dendrogram with bootstrap/corpus-resampling support (`scripts/tree_analysis.py` is the baseline)
- [ ] Null-baseline report for every embedding claim (random-metric and shuffled nulls; report free-parameter count)
- [ ] Derivative test: close relatives (clang, PyPy, GraalVM, Scala) attach as short branches near their scaffold

---

## Acceptance Criteria

- All 8 dimensions have at least one VERIFIED value per implementation
- No classification contradicts consensus expert knowledge
- Similarity scores show monotonic relationship with paradigm distance
  (purely-functional vs logic > purely-functional vs imperative)
