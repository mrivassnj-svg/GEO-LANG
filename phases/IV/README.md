# Phase IV — Geometric Encoding and Transformations

**Status:** 🔵 In progress  
**Spec:** [`specs/phase_IV_hybrid_geometry.md`](../../specs/phase_IV_hybrid_geometry.md)

---

## Objective

Define an encoding function `φ` that maps an implementation identity record
to a point (or region) in the GEO-LANG feature space `G`, and characterise
the transformations (projections, expansions, composition) that preserve
meaningful structure.

---

## Working hypothesis: hybrid geometric structure

Three candidate geometric structures were considered:

| Candidate | Description |
|-----------|-------------|
| A. Metric space | Implementations as points; distances as computational differences |
| B. Graph / network | Implementations as nodes; architectural relationships as edges |
| **C. Hybrid (working hypothesis)** | **Product space for internal structure + relationship graph for connections** |

**A single Euclidean space is insufficient** because the 8 GEO-LANG dimensions
use four fundamentally different mathematical types (sets, categorical values,
directed graphs, semantic structures).  Concatenating them and applying L2
would bias similarity toward the largest vocabularies.

The proposed structure is a **typed product space**:

```
G = G_SET × G_CAT × G_REL × G_DGRAPH × G_GRAPH × G_SEM
```

with a per-component distance combined as a weighted mean over non-NaN
(evidenced) components.

This is a research hypothesis, not an assumption of superiority.  It must be
tested and proved before v0.7 adopts it.  See the full specification in
[`specs/phase_IV_hybrid_geometry.md`](../../specs/phase_IV_hybrid_geometry.md).

---

## Critical design decisions resolved in this phase

| Decision | Resolution |
|----------|-----------|
| Vocabulary ordering | `OrderedVocabulary = Tuple[str, ...]` (lexicographic, not frozenset) |
| UNKNOWN vs empty set | UNKNOWN → NaN sub-vector; empty set → zero sub-vector |
| Negative weights | `validate_weights` raises `ValueError` for any weight ≤ 0 |
| Triangle inequality | Must be proved for the hybrid combination (Phase V) |

---

## Research Questions

1. Does the hybrid product space `G` admit a well-defined pseudo-metric?
2. Can the triangle inequality be proved for the weighted hybrid distance?
3. Is the Euclidean approximation (after vocabulary normalisation) close
   enough to the hybrid metric for practical use?
4. How does the relationship graph `R` interact with distances in `G`?

---

## Planned Deliverables

- [x] `geolang/embed.py` — typed interface stub: `encode_record`, `distance`, `project`, `make_vocabulary`, `validate_weights`, `validate_terms`
- [ ] `specs/phase_IV_hybrid_geometry.md` formal spec — **draft written, not yet validated**
- [ ] Numerical implementation of `encode_set`, `encode_categorical`, `encode_pipeline`
- [ ] `encode_record` with NaN sentinel for UNKNOWN dimensions
- [ ] `distance` with NaN-masked weighted combination
- [ ] Graph edit distance approximation for `G_GRAPH` (F-CONCURRENCY)
- [ ] Semantic lattice design for `G_SEM` (F-CONTROL)
- [ ] 2-D PCA/UMAP projection of 10-implementation corpus
- [ ] Proof that hybrid combination satisfies pseudo-metric axioms (Phase V)

---

## Connection to v0.6

The v0.6 `compare.py` Jaccard scores are a first-order approximation of the
intended hybrid distances:

```
v0.6 score(A, B, dim_i)  ≈  1 - d_i(φ_i(A), φ_i(B))
```

They are useful for validating the research direction but should not be
described as geometric measurements until Phase IV is complete.

---

## Open questions

1. Is the semantic lattice for F-CONTROL derivable from the existing taxonomy,
   or does it require a new partial order over control-mechanism names?
2. Should the relationship graph R be integrated into the distance function,
   or kept as a separate structure?
3. Can the hybrid metric be approximated by L2 after per-component normalisation?
4. Should DERIVED evidence inflate the per-component distance slightly relative
   to VERIFIED evidence for the same value?
