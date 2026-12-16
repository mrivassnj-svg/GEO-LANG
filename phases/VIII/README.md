# Phase VIII — Research Publication and Reproducible Specification

**Status:** 🟡 Planned

---

## Objective

Produce a citable, peer-reviewable research paper and a fully reproducible
specification package that allows independent researchers to replicate all
GEO-LANG results from the published corpus and code.

---

## Research Questions

1. What is the minimal reproducibility package required for independent
   replication of all published similarity scores?
2. Which publication venue(s) are appropriate for a formal ontology +
   empirical validation paper?
3. How should the specification be versioned and archived for long-term
   citability?

---

## Planned Deliverables

### Paper

- [ ] Draft manuscript: `specs/geolang_paper.tex`
- [ ] Abstract: formal foundation + pilot results + validation
- [ ] Target venues: POPL, OOPSLA, or a programming-language theory workshop

### Specification

- [ ] `specs/geolang_spec_v1.0.pdf` — self-contained formal specification
- [ ] All 8 phase deliverables bundled in a versioned release
- [ ] Zenodo / OSF DOI deposit for long-term archiving

### Reproducibility Package

- [ ] `scripts/reproduce_all.sh` — one-command full replication
- [ ] Frozen corpus snapshot with SHA-256 checksums
- [ ] Docker / Nix environment for reproducible Python environment
- [ ] CI workflow (`.github/workflows/ci.yml`) that re-runs all tests
  and re-computes similarity scores on every push

---

## Target Timeline

| Milestone | Target |
|-----------|--------|
| Phase I–III formal writeup | After Phase V proofs |
| Phase IV–V proofs complete | After Phase VII validation |
| Paper draft v0.1 | After Phase VII acceptance criteria met |
| Submission | TBD |

---

## Connection to Implementation

The CI workflow (`scripts/ci.yml`) will run the same `pytest` suite used in
Phase VI to guarantee that the published scores are reproducible from the
archived corpus.
