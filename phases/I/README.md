# Phase I — Formal Mathematical Foundation

**Status:** 🔵 In progress

---

## Objective

Establish the mathematical structures that underpin the GEO-LANG ontology.
The goal is a rigorous, language-independent foundation from which every later
phase derives its definitions.

---

## Research Questions

1. What is the minimal algebraic structure needed to represent an arbitrary
   programming language implementation without loss of precision?
2. Can the feature space be modelled as a metric space with a well-defined
   distance function?
3. What are the conditions under which two feature vectors are considered
   *equivalent*, *similar*, or *orthogonal*?

---

## Key Formal Objects

| Object | Description |
|--------|-------------|
| **Feature space** `𝔽` | A product of typed mathematical structures (sets, relations, graphs, categories) indexed by dimension ID |
| **Implementation vector** `v(I)` | The image of an implementation `I` in `𝔽` under the encoding function `φ` |
| **Evidence functor** `E` | A functor from the category of raw observations to the category of annotated feature values |
| **Similarity measure** `d(·,·)` | A pseudo-metric on comparable projections of `𝔽` |

---

## Planned Deliverables

- [ ] Formal definition of the feature space `𝔽` as a typed product structure
- [ ] Proof that the evidence-filtered similarity function satisfies pseudo-metric axioms
- [ ] Category-theoretic formulation of the encoding and projection maps
- [ ] LaTeX source in `specs/phase_I_foundation.tex`

---

## Connection to Implementation

The v0.6 `model.py` instantiates `MathRepr` types (Set, Categorical,
DirectedGraph, …) that correspond directly to the typed components of `𝔽`.
The `evidence.py` `Annotated` wrapper is the concrete realisation of `E`.

---

## References

- Awodey, S. *Category Theory* (2010)
- Mac Lane, S. *Categories for the Working Mathematician* (1998)
- Jaccard, P. "Distribution de la flore alpine dans le bassin des Dranses" (1901)
