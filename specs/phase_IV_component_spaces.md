# GEO-LANG — Component Space Specifications

**Document status:** Draft v0.1  
**Phase:** IV (Geometric Encoding and Transformations)  
**Depends on:** `specs/phase_I_missing_data.md`, `specs/phase_IV_hybrid_geometry.md`

---

## 1. Overview

The GEO-LANG product space is:

```
G = G_SET^k × G_CAT × G_DGRAPH × G_GRAPH × G_SEM
```

This document gives each component a formal domain, encoding function,
distance function, and the mathematical properties that hold or are open.

The components correspond to the 8 feature dimensions as follows:

| Dimension | Component | Type in v0.6 | §  |
|-----------|-----------|-------------|-----|
| F-PARADIGM | G_SET | Set | 2 |
| F-EXECUTION | G_CAT | Categorical | 3 |
| F-TYPING | G_SET + G_REL | Set / Relation | 4 |
| F-MEMORY | G_SET + G_REL | Set / Relation | 5 |
| F-CONCURRENCY | G_GRAPH | Graph (ConcurrencyGraph + normalised GED, EXACT v0.7.6) | 6 |
| F-INTEROP | G_REL | Relation | 7 |
| F-COMPILATION | G_DGRAPH | Directed graph | 8 |
| F-CONTROL | G_SEM | Semantic structure | 9 |

---

## 2. G_SET — Set-valued dimensions (F-PARADIGM)

### 2.1 Domain

Let `V` be an `OrderedVocabulary` of `n` canonical terms.

```
G_SET(V) = { S ⊆ V }  ≅  {0,1}^n
```

A corpus value is a `frozenset` of terms drawn from `V`. Its encoding is a
binary indicator vector of length `n`.

### 2.2 Encoding

```
encode_set(S, V)[i] = 1.0  if  V[i] ∈ S
                      0.0  otherwise
```

where `V[i]` is the i-th term in lexicographic order.

**Invariant:** Every term in `S` must be in `V`. Unknown terms raise
`ValueError` (see `validate_terms` in `embed.py`) — they would otherwise
silently produce a zero bit indistinguishable from known-absent terms.

### 2.3 Distance

```
d_SET(S, T) = 1 − Jaccard(S, T) = 1 − |S ∩ T| / |S ∪ T|
```

**Edge case:** `d_SET(∅, ∅) = 0` by convention (both empty → identical).  
This requires explicit handling: `0/0` is undefined arithmetically but `∅ = ∅`
is true, so the distance should be `0`, not `NaN`.

### 2.4 Properties

| Property | Status | Proof sketch |
|----------|--------|-------------|
| Non-negativity: `d ≥ 0` | ✅ Holds | Jaccard ∈ [0,1]; `1 − Jaccard ∈ [0,1]` |
| Identity: `d(S,S) = 0` | ✅ Holds | `Jaccard(S,S) = |S|/|S| = 1`; edge case `∅`: by convention |
| Symmetry: `d(S,T) = d(T,S)` | ✅ Holds | Intersection and union are symmetric |
| Triangle inequality | ✅ Proved | Jaccard distance is a metric on sets (Levandowsky & Winter 1971) |
| Separation: `d(S,T)=0 ⟹ S=T` | ✅ Holds | `Jaccard=1 ⟺ S=T` for non-empty sets; ∅ case handled by convention |

**G_SET is a metric space** when the vocabulary is closed (all terms present in
any corpus value are in V).

---

## 3. G_CAT — Categorical dimension (F-EXECUTION)

### 3.1 Domain

Let `V` be an `OrderedVocabulary` of `m` execution model names.

```
G_CAT(V) = V  (a finite set)
```

A corpus value is a single string drawn from `V`.

### 3.2 Encoding

```
encode_categorical(v, V)[i] = 1.0  if  V[i] = v
                               0.0  otherwise
```

One-hot vector of length `m`.

### 3.3 Distance

```
d_CAT(v, w) = 0  if  v = w
              1  otherwise
```

This is the discrete metric on a finite set.

### 3.4 Properties

| Property | Status | Proof sketch |
|----------|--------|-------------|
| Non-negativity | ✅ | Values are 0 or 1 |
| Identity | ✅ | `d(v,v) = 0` by definition |
| Symmetry | ✅ | Equality is symmetric |
| Triangle inequality | ✅ | `d(v,w) ≤ d(v,u) + d(u,w)`: if `v=w`, LHS=0 ≤ RHS; if `v≠w`, LHS=1, and either `v≠u` or `u≠w` so RHS ≥ 1 |
| Separation | ✅ | `d(v,w)=0 ⟹ v=w` by definition |

**G_CAT is a metric space** (the discrete metric).

**Limitation:** The discrete metric cannot represent that `JIT_compiler` is
closer to `hybrid_AOT_JIT` than to `WAM_bytecode_interpreter`. A sub-taxonomy
with a partial order over execution models would enable a richer distance.
This is noted as a known coarseness, deferred to v0.8.

---

## 4. G_SET_REL — Set/Relation dimensions (F-TYPING, F-MEMORY)

### 4.1 Domain

F-TYPING and F-MEMORY are declared as `Set/Relation` in the ontology.
In v0.6, corpus values are stored as flat frozensets of canonical terms.
The relational structure (pairs of terms) is not yet encoded.

**v0.6 treatment:** treat as `G_SET` (§2). Distance = `1 − Jaccard` on the
flat frozenset.

**v0.7 target:** split each dimension into:
- A set component: properties that hold individually (e.g. `static`, `strong`)
- A relation component: properties that are pairwise (e.g. `static` *implies*
  `manifest` in some systems, `static` *requires* `nominative` in others)

The relation component would use:

```
d_REL(R, S) = 1 − Jaccard(R, S)   where R, S are sets of pairs
```

This is the same formula as `d_SET` but applied to the set of relation tuples.

### 4.2 Known gap

Until corpus values carry explicit relation structure, `G_SET_REL` is
approximated by `G_SET`. This approximation is noted in every docstring where
it applies.

---

## 5. G_SET_REL (F-MEMORY)

Same treatment as §4. Memory model properties (GC discipline, allocation
strategy) are stored as flat sets. Relational structure (e.g. `generational_gc`
*subsumes* `mark_sweep`) is deferred to v0.7.

---

## 6. G_GRAPH — Graph-valued dimension (F-CONCURRENCY)

### 6.1 Domain

A concurrency model is a graph `C = (N, E)` where:
- `N ⊆ V_CONCURRENCY` is a set of concurrency primitive names
- `E ⊆ N × N` is a set of directed interaction edges

**v0.7.8 implementation:** `ConcurrencyGraph` stores `N` and `E`.
Distance uses the **Jaccard similarity over the combined node+edge universe**:

```
set(G) = N union E

d_GRAPH(G_A, G_B) = 1 - Jaccard(set(G_A), set(G_B))
                  = 1 - |set(G_A) intersect set(G_B)| / |set(G_A) union set(G_B)|
```

Nodes are strings; edges are `frozenset({u,v})` pairs — the two types are
disjoint, so set intersection and union count shared nodes and shared edges
separately without aliasing.

**v0.7.6-v0.7.7 (historical):** distance used the pair-normalised GED
`(|N_A sym_diff N_B| + |E_A sym_diff E_B|) / (|N_A|+|N_B|+|E_A|+|E_B|)` which was
found to violate the triangle inequality for size-mismatched graphs.
Replaced by Jaccard combined in v0.7.8.  See
`specs/phase_V_metric_proof.md §7.1` (counterexample) and §7.2 (replacement proof).

Backward compatibility: flat frozensets (v0.6) are auto-converted via
`ConcurrencyGraph.from_list()` — edges empty, Jaccard degenerates to
standard set Jaccard on node names (identical behaviour to v0.6).

### 6.2 Properties of v0.7.8 (implemented)

| Property | Status |
|----------|--------|
| Non-negativity | ✅ |set_A intersect set_B| ≤ |set_A union set_B|, so 1−Jaccard ≥ 0 |
| Identity: `d(G,G) = 0` | ✅ set(G_A)=set(G_B) iff Jac=1 iff d=0 |
| Symmetry | ✅ Intersection and union are symmetric |
| Triangle inequality | ✅ Proved — Jaccard distance is a metric (Theorem 7.2) |
| Separation: `d=0 => G_A=G_B` | ✅ set(G_A)=set(G_B) iff N_A=N_B and E_A=E_B (types disjoint) |
| Computation | ✅ O(|N|+|E|) — tractable for GEO-LANG corpus sizes |

**G_GRAPH is a full metric space** (not merely pseudo-metric).
Full proof in `specs/phase_V_metric_proof.md §7.2` (Theorem 7.2).
See `geolang/compare.py:_jaccard_graph` and `geolang/embed.py:encode_concurrency`.
---

## 7. G_REL — Relation dimension (F-INTEROP)

### 7.1 Domain

An interoperability record is a set of directed pairs:

```
R ⊆ V_INTEROP × V_INTEROP
```

where each pair `(mechanism, target)` asserts that the implementation
supports interoperability via `mechanism` with `target`.

**v0.6 treatment:** Only the mechanism names are stored as a flat frozenset.
Distance = `1 − Jaccard` on mechanism names.

**v0.7 target:** Store relation pairs and use:

```
d_REL(R_A, R_B) = 1 − Jaccard(R_A, R_B)
```

where `R_A, R_B` are sets of string pairs. This is a strict extension of the
set distance and inherits its metric properties.

---

## 8. G_DGRAPH — Directed graph dimension (F-COMPILATION)

### 8.1 Domain

A compilation pipeline is `P = (N, E)` where:
- `N ⊆ V_STAGES` is a frozenset of stage names from `taxonomy.F_COMPILATION_STAGES`
- `E ⊆ N × N` is a frozenset of directed data-flow edges

Corpus values are stored as `PipelineGraph` objects (see `model.py`).

### 8.2 Encoding

```
encode_pipeline(P, V)[i]              = 1.0  if  V[i] ∈ P.nodes  (node membership)
encode_pipeline(P, V)[|V| + i×|V|+j] = 1.0  if  (V[i],V[j]) ∈ P.edges  (adjacency)
```

Total length: `|V| + |V|²`.

### 8.3 Distance (v0.6 — node+edge Jaccard)

```
d_DGRAPH(P_A, P_B) = 1 − [0.5 × Jaccard(N_A, N_B) + 0.5 × Jaccard(E_A, E_B)]
```

This is not identical to graph edit distance; it treats nodes and edges as
symmetric sets. It satisfies the same metric axioms as G_SET because it is
a convex combination of two Jaccard distances.

### 8.4 Properties

| Property | Status | Proof sketch |
|----------|--------|-------------|
| Non-negativity | ✅ | Both Jaccard terms ∈ [0,1] |
| Identity | ✅ | `Jaccard(N,N) = Jaccard(E,E) = 1` ⟹ combined sim = 1 ⟹ dist = 0 |
| Symmetry | ✅ | Jaccard is symmetric |
| Triangle inequality | ✅ | Convex combination of two metrics is a metric (proof below) |
| Separation | ✅ | `dist=0 => N_A=N_B and E_A=E_B => P_A=P_B` |

**G_DGRAPH (v0.6) is a metric space.**

**Proof of triangle inequality for F-COMPILATION (convex combination, v0.7.8 audit).**

Let `d_N(P,Q) = 1 − Jaccard(N_P, N_Q)` and `d_E(P,Q) = 1 − Jaccard(E_P, E_Q)`.
Both are metrics on finite sets (Levandowsky & Winter 1971).
The F-COMPILATION distance is a convex combination:

```
d_DGRAPH(P, Q) = 0.5 d_N(P, Q) + 0.5 d_E(P, Q)
```

Any non-negative linear combination of metrics is a metric:

- M1 (non-negativity): d_N >= 0 and d_E >= 0 with positive coefficients => d_DGRAPH >= 0.
- M2-forward: P=Q => d_N=d_E=0 => d_DGRAPH=0.
- M2-converse: d_DGRAPH=0 and both terms non-negative => d_N=d_E=0 => N_P=N_Q and E_P=E_Q => P=Q.
- M3 (symmetry): both sub-metrics are symmetric; sum preserves symmetry.
- M4 (triangle): for any triple P, Q, R:

```
d_DGRAPH(P,R) = 0.5 d_N(P,R) + 0.5 d_E(P,R)
              ≤ 0.5 [d_N(P,Q)+d_N(Q,R)] + 0.5 [d_E(P,Q)+d_E(Q,R)]
              = d_DGRAPH(P,Q) + d_DGRAPH(Q,R)
```

Each inequality uses the triangle inequality of the respective sub-metric.  ✓

**Adversarial note (v0.7.8):** Unlike the pair-normalised GED (F-CONCURRENCY §6.1,
historical), the convex-combination formula has no pair-dependent normalisation —
denominators in d_N and d_E are union sizes, not paired across the triple.
No adversarial violation was found and none can exist for this formula.

**v0.7 consideration:** Replace with normalised directed GED for more
structural sensitivity. The node+edge Jaccard treats adding an isolated node
as equivalent to adding an edge — GED distinguishes these.

---

## 9. G_SEM — Semantic structure dimension (F-CONTROL)

### 9.1 Domain

Control mechanisms form a semantic lattice:
- Each term in `V_CONTROL` is a node in a partial order `(V_CONTROL, ≤)`
- `a ≤ b` means "mechanism `a` subsumes or implies mechanism `b`"
- An implementation's F-CONTROL value is a *downward-closed set* (or
  *antichain*) in this lattice

**v0.6 treatment:** No lattice is defined. Corpus values are flat frozensets.
Distance = `1 − Jaccard` (approximation).

**v0.7 target:** Define the partial order over `V_CONTROL`, then use:

```
d_SEM(S, T) = 1 − |S ∩ T| / |S ∪ T|
```

where intersection and union respect the lattice ordering (i.e. if `a ≤ b`
and `a ∈ S`, then `b` is implicitly in `S` via the closure).

### 9.2 Partial order over V_CONTROL (proposed)

A partial initial ordering (requires Phase I formal review before adoption):

```
tail_call_optimisation ≤ continuations
backtracking           ≤ continuations
delimited_continuations ≤ continuations
coroutines             ≤ continuations
generators             ≤ coroutines
async_coroutines       ≤ coroutines
tactics                ≤ proof_search
```

This is a research hypothesis. It requires validation against the Phase VII
expert review (§6 of the research agenda).

### 9.3 Known gap

The partial order is not yet defined or validated. Until it is, G_SEM is
approximated by G_SET. This approximation is explicitly noted in `compare.py`
and `embed.py`.

### 9.4 Properties of the v0.7 target

| Property | Status |
|----------|--------|
| Non-negativity | ✅ Jaccard-based |
| Identity | ✅ |
| Symmetry | ✅ |
| Triangle inequality | ✅ (inherits from Jaccard on sets if lattice closure is applied consistently) |
| Semantic accuracy | 🔵 Requires validated partial order (Phase I + VII) |

---

## 10. Component distance summary table

| Component | Dimension(s) | v0.6 distance | v0.7 target | Metric? (v0.6) |
|-----------|-------------|--------------|-------------|----------------|
| G_SET | F-PARADIGM | 1 − Jaccard(S,T) | Same | ✅ Metric |
| G_CAT | F-EXECUTION | Discrete (0/1) | Add sub-taxonomy partial order | ✅ Metric |
| G_SET_REL | F-TYPING, F-MEMORY | 1 − Jaccard(S,T) | 1 − Jaccard(pairs) | ✅ Metric (approx) |
| G_GRAPH | F-CONCURRENCY | Jaccard on combined node+edge set | Same (v0.7.8) | ✅ Full metric (Theorem 7.2, v0.7.8) |
| G_REL | F-INTEROP | 1 − Jaccard(S,T) | 1 − Jaccard(pairs) | ✅ Metric (approx) |
| G_DGRAPH | F-COMPILATION | 1 − [0.5 Jac_N + 0.5 Jac_E] | Normalised directed GED | ✅ Metric |
| G_SEM | F-CONTROL | 1 − Jaccard(S,T) | Lattice-closed Jaccard | ✅ Metric (approx) |

All v0.6 component distances are metrics (or metric approximations).  
The aggregate hybrid distance is treated in `specs/phase_V_metric_proof.md`.
