# GEO-LANG Phase IV — Hybrid Geometric Space Specification

**Document status:** Draft v0.1 — research hypothesis, not yet validated  
**Target version:** GEO-LANG v0.7  
**Depends on:** Phase I (mathematical foundation), Phase II (feature ontology)

---

## 1. The core question

What is the geometric structure of computational identity?

Three candidate structures are worth considering:

| Candidate | Description | Limitation |
|-----------|-------------|------------|
| A. Metric space | Implementations occupy positions; distances represent computational differences | A single Euclidean metric cannot uniformly represent categorical, set, graph, and semantic features |
| B. Graph / network | Implementations are connected through architectural relationships and shared mechanisms | Graph topology captures relationships but not the internal structure of each implementation |
| C. Hybrid geometric structure | Implementations occupy a multidimensional product space; their relationships form a graph over that space | More expressive; complexity of the distance metric requires careful proof |

**Working hypothesis: C.**

A single Euclidean vector space is too restrictive for the heterogeneous
structures GEO-LANG is trying to represent.  The 8 feature dimensions use
four fundamentally different mathematical structures:

| Dimension | Declared type | Homogeneous with Euclidean? |
|-----------|--------------|----------------------------|
| F-PARADIGM | Set | Partially (binary vector embedding) |
| F-EXECUTION | Categorical | No — one-hot, not ordinal |
| F-TYPING | Set / Relation | Partially |
| F-MEMORY | Set / Relation | Partially |
| F-CONCURRENCY | Graph | No — topology is not a scalar |
| F-INTEROP | Relation | Partially |
| F-COMPILATION | Directed graph | No — adjacency structure |
| F-CONTROL | Semantic structure | No — lattice / reachability |

This is a research hypothesis, not an assumption of superiority.
It must be tested against alternatives before v0.7 commits to it.

---

## 2. Proposed structure: the GEO-LANG product space G

### 2.1 Definition

Let the GEO-LANG feature space G be the **typed product**:

```
G = G_SET^k × G_CAT × G_REL^m × G_DGRAPH × G_GRAPH × G_SEM
```

where each component is a distinct mathematical space:

| Component | Dimensions | Structure | Similarity / distance |
|-----------|-----------|-----------|----------------------|
| G_SET | F-PARADIGM, F-TYPING, F-MEMORY, F-INTEROP (set parts) | {0,1}^n binary vector space | Hamming / Jaccard |
| G_CAT | F-EXECUTION | Finite set (one-hot) | Discrete metric: 0 if equal, 1 otherwise |
| G_REL | F-TYPING, F-MEMORY, F-INTEROP (relation parts) | Set of pairs | Jaccard on pairs |
| G_DGRAPH | F-COMPILATION | (Node set) × (Edge set) | Node Jaccard + Edge Jaccard |
| G_GRAPH | F-CONCURRENCY | Undirected graph | Graph edit distance (planned) |
| G_SEM | F-CONTROL | Semantic lattice | Lattice distance / reachability (planned) |

### 2.2 Encoding function phi

The encoding function maps an implementation record to a point in G:

```
phi : I -> G
phi(I) = (phi_SET(I), phi_CAT(I), phi_REL(I), phi_DGRAPH(I), phi_GRAPH(I), phi_SEM(I))
```

Each component function uses the OrderedVocabulary for its dimension to
produce a fixed-length vector.  UNKNOWN evidence produces a zero sub-vector
paired with `EvidenceState.UNKNOWN` in the `StateMask` — never a NaN sentinel.
Known-empty evidence (VERIFIED empty set) also produces a zero sub-vector but
with `EvidenceState.PRESENT`.  The mask is the sole distinguisher; numeric
values never encode evidence state (see `specs/phase_I_missing_data.md §4`).

### 2.3 Distance and coverage — (D, C) pair

**Revised** (see `phase_V_missing_data_counterexamples.md §2–4`):
A single NaN-masked distance is not a pseudo-metric when active domains differ
across pairs. The comparison output is a **(D, C) pair**:

```
D(A, B; Omega) = architectural distance over declared domain Omega
C(A, B; Omega) = evidence coverage (fraction of Omega that was active)
```

A result with `D = 0, C = 0.2` is not equivalent to `D = 0, C = 1.0`.

The triangle inequality holds only over a fixed metric-valid domain
`Omega*(A,B,C) = Active(A,B) ∩ Active(B,C) ∩ Active(A,C)`.

Per-component distances (unchanged):

| Component | d_i | Properties |
|-----------|-----|-----------|
| G_SET | 1 - Jaccard | Metric |
| G_CAT | Discrete (0/1) | Metric |
| G_REL | 1 - Jaccard on pairs | Metric |
| G_DGRAPH | 1 - (0.5 * Jaccard_nodes + 0.5 * Jaccard_edges) | Metric |
| G_GRAPH | Graph edit distance (normalised) | Metric (NP-hard exact; approx planned) |
| G_SEM | Lattice distance | Metric if lattice is well-defined |

### 2.4 Relationship graph R

Independently of the product space, implementations are connected by a
**relationship graph R = (V, E)** where:

- V = set of all encoded implementations
- E = directed edges labelled with relationship type

Planned relationship types:

| Label | Meaning | Example |
|-------|---------|---------|
| `version_of` | Later version of same implementation | CPython 3.11 → CPython 3.12 |
| `dialect_of` | Restricted or extended dialect | C89 → C17 |
| `shares_backend` | Two frontends sharing a backend | GCC C → GCC C++ |
| `inspired_by` | Architectural influence | CPython → PyPy |
| `interoperates_with` | Documented interoperability | CPython → LuaJIT (via cffi) |

R is not used for similarity scoring in v0.7 but enables future queries such
as "how does the encoding of an implementation change across versions?"

---

## 3. What must be proved before claiming hybrid metric structure

The hybrid distance d is not automatically a metric.  The following properties
must be proved for the specific combination chosen:

| Property | Required for | Current status |
|----------|-------------|----------------|
| d(x, x) = 0 | Pseudo-metric | Trivially true for all component distances |
| d(x, y) = d(y, x) | Pseudo-metric | True for Jaccard; must verify for graph edit |
| d(x, z) <= d(x,y) + d(y,z) | Pseudo-metric | True for Jaccard (convex combination of pseudo-metrics); requires proof for graph edit and lattice components |
| d(x,y) = 0 => x = y | Full metric | False in general (two different sets can have Jaccard distance 0 only if equal); holds if vocabularies are closed |
| State-mask exclusion preserves triangle inequality | State-masked sub-space | Open question — Phase V deliverable |

---

## 4. Why not pure Euclidean space

The Euclidean metric assumes that all coordinates are commensurable — that
the difference between coordinate i and coordinate j means the same thing.

For GEO-LANG this is false:
- A one-hot F-EXECUTION dimension has L2 distance 0 or sqrt(2) only
- A binary F-PARADIGM set has L2 distance bounded by sqrt(|vocabulary|)
- These two are not comparable on the same scale

Embedding everything into R^n via concatenation and applying L2 would
conflate the scales of set-valued dimensions (dimension = vocabulary size,
typically 10–50) with categorical dimensions (dimension = cardinality of
execution models, currently 7).  The result would bias similarity toward
the largest vocabularies.

The hybrid product space avoids this by normalising within each component
before combining.

---

## 5. Test cases for the hybrid metric (Phase VII)

The following pairs from the current 10-implementation corpus should serve
as anchoring test cases:

| Pair | Expected behaviour | Reason |
|------|--------------------|--------|
| gcc / rustc | High overall similarity, 1.0 on G_DGRAPH | Same AOT pipeline, C ABI |
| cpython / luajit | Moderate: share bytecode interpretation, differ in GC | |
| ghc / coq | Moderate on G_SEM (both have tactic/proof control) | Coq is Haskell-adjacent |
| swi_prolog / erlang_otp | Low overall; share only backtracking/unification heritage | |
| gcc / swi_prolog | Near-zero across all components | Architecturally orthogonal |

If the hybrid metric produces scores that contradict these expectations without
justification, the component distances or weights require revision.

---

## 6. v0.7 implementation plan

| Step | Task | Prerequisite |
|------|------|-------------|
| 1 | Formalise vocabulary generation: `make_vocabulary` using `taxonomy.py` | Phase II taxonomy frozen |
| 2 | Implement `encode_set`, `encode_categorical`, `encode_pipeline` | Step 1 |
| 3 | Implement `encode_record` with `EvidenceState` mask for UNKNOWN/CONFLICTING ✅ | Step 2 |
| 4 | Implement `distance` with state-mask weighted combination (Jaccard/angular) ✅ | Step 3 |
| 5 | Implement `project` | Step 3 |
| 6 | Prove pseudo-metric properties for Jaccard + discrete combination | Step 4 |
| 7 | Implement graph edit distance approximation for G_GRAPH | Step 4 |
| 8 | Design semantic lattice for G_SEM (F-CONTROL) | Phase I formal foundation |
| 9 | Prove triangle inequality for the full hybrid distance | Steps 6–8 |
| 10 | PCA/UMAP projection of 10-implementation corpus | Steps 3–4 |
| 11 | Validate test cases from Section 5 | Step 10 |

---

## 7. Open questions

1. **Is the semantic lattice for F-CONTROL derivable from the existing taxonomy,
   or does it require a new structure?**  The taxonomy for F-CONTROL is a flat
   set of mechanism names.  A lattice requires a partial order over those names.
   Defining the partial order is a Phase I deliverable.

2. **Should the relationship graph R be integrated into the distance function,
   or remain a separate structure?**  Integrating it would allow "architectural
   influence" to reduce distance — but this risks conflating historical lineage
   with computational similarity.  Keep them separate until there is empirical
   evidence that lineage correlates with architectural similarity.

3. **Can the hybrid metric be approximated by a pure L2 metric with appropriate
   normalisation?**  This would simplify the implementation and enable standard
   ML tools.  Test after Step 10.

4. **How does evidence level interact with the hybrid metric?**  The current
   model is binary: PRESENT (VERIFIED/DERIVED/EMPIRICAL/INFERRED) or excluded
   (UNKNOWN/NOT_APPLICABLE/CONFLICTING).  A graded approach — where DERIVED
   evidence inflates per-component distance slightly compared to VERIFIED — would
   model epistemic uncertainty geometrically but requires a formal justification
   before adoption.  Deferred to Phase I formal foundation.

---

## 8. Relationship to existing v0.6 similarity scores

The v0.6 `compare.py` Jaccard scores are **not** distances in the product
space G.  They are per-dimension similarity coefficients combined by an
equal-weight mean.  The relationship is:

```
v0.6 score(A, B, dim_i)  ~=  1 - d_i(phi_i(A), phi_i(B))
```

for set-valued dimensions.  For the categorical F-EXECUTION dimension the
relationship holds exactly.  For graph dimensions the v0.6 Jaccard on nodes
is a coarser approximation than the planned node+edge Jaccard.

The v0.6 scores are therefore a **first-order approximation** of the hybrid
distance, not a preliminary geometric embedding.  They are useful for
validating the direction but should not be described as geometric measurements.
