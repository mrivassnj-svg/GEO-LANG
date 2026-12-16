# Phase IV — Geometric Encoding and Transformations

**Status:** 🟡 Planned

---

## Objective

Define an encoding function `φ` that maps an implementation identity record
to a point (or region) in the GEO-LANG feature space `𝔽`, and characterise
the transformations (projections, expansions, composition) that preserve
meaningful structure.

---

## Research Questions

1. What geometric structure does the feature space `𝔽` carry?
   (Metric space? Lattice? Simplicial complex?)
2. How should set-valued dimensions be embedded in a vector space
   for downstream geometric operations?
3. What transformations of an encoding are semantics-preserving
   vs semantics-altering?

---

## Planned Formal Objects

| Object | Definition |
|--------|-----------|
| `φ : I → 𝔽` | Encoding function: implementation → feature vector |
| `π_S : 𝔽 → 𝔽_S` | Projection onto a subset S of dimensions |
| `τ : 𝔽 → ℝⁿ` | Embedding into a real vector space (for ML / visualisation) |
| `d(φ(A), φ(B))` | Distance in the encoded space |

---

## Relationship to v0.6 Similarity

The v0.6 `compare.py` already implements a Jaccard-based similarity score over
comparable dimension pairs.  Phase IV formalises this as a proper distance
function and explores alternative encodings (TF-IDF, Hamming on binarised
vocabularies, graph-edit distance for `F-COMPILATION`).

---

## Planned Deliverables

- [ ] Formal definition of `φ` and proof of injectivity conditions
- [ ] Survey of embedding strategies per `MathRepr` type
- [ ] Prototype `geolang/embed.py` — numerical encoding of feature records
- [ ] Visualisation: 2-D PCA/UMAP projection of pilot corpus
- [ ] Distance metric comparison: Jaccard vs cosine vs graph-edit

---

## Open Questions

- Can the evidence level be incorporated into the distance (e.g. uncertainty
  inflates the distance)?
- Is there a natural topology on the space that respects paradigm boundaries?
