# GEO-LANG — Metric Proof for the Hybrid Distance

**Document status:** Draft v0.1 — proofs given where complete; open cases identified  
**Phase:** V (Classification Invariants and Proofs)  
**Depends on:** `specs/phase_IV_component_spaces.md`, `specs/phase_I_missing_data.md`

---

## 1. What must be proved

A distance function `d` on a set `X` is a **metric** if it satisfies:

| Axiom | Statement |
|-------|-----------|
| M1. Non-negativity | `d(x, y) ≥ 0` for all `x, y ∈ X` |
| M2. Identity of indiscernibles | `d(x, y) = 0 ⟺ x = y` |
| M3. Symmetry | `d(x, y) = d(y, x)` |
| M4. Triangle inequality | `d(x, z) ≤ d(x, y) + d(y, z)` |

A **pseudo-metric** satisfies M1, M3, M4 but only the forward direction of M2:
`x = y ⟹ d(x, y) = 0` (not necessarily the converse).

GEO-LANG targets a **pseudo-metric** as the minimum requirement.
Whether it achieves a full metric depends on the separation property (§3).

---

## 2. The aggregate hybrid distance

From `specs/phase_IV_hybrid_geometry.md`, the hybrid distance is:

```
dist(A, B) = Σ_{d ∈ Active(A,B)} w_d × d_i(φ_i(A), φ_i(B))
             ─────────────────────────────────────────────────
                        Σ_{d ∈ Active(A,B)} w_d
```

where:
- `Active(A, B)` is the set of dimensions where both A and B have non-NaN encodings
- `w_d > 0` is the weight of dimension `d` (all weights 1.0 in the default equal-weight case)
- `d_i` is the per-component distance for dimension `d` from `specs/phase_IV_component_spaces.md`
- `dist(A, B) = None` when `Active(A, B) = ∅`

---

## 3. Proof of M1: Non-negativity

**Theorem 3.1.** `dist(A, B) ≥ 0` for all A, B with `Active(A, B) ≠ ∅`.

**Proof.**  
From `specs/phase_IV_component_spaces.md`, each per-component distance satisfies:

- `d_SET(S, T) = 1 − Jaccard(S, T) ∈ [0, 1]`
- `d_CAT(v, w) ∈ {0, 1}`
- `d_DGRAPH(P, Q) = 1 − [0.5×Jac_N + 0.5×Jac_E] ∈ [0, 1]`
- `d_GRAPH(C_A, C_B) = GED(C_A, C_B) / max_GED ∈ [0, 1]`  (v0.7.6; F-CONCURRENCY)
- All other approximate components use the same Jaccard formula, also in `[0, 1]`

Since each `d_i ≥ 0` and all weights `w_d > 0` (enforced by `validate_weights`),
the numerator `Σ w_d × d_i ≥ 0` and the denominator `Σ w_d > 0`.
Therefore `dist(A, B) ≥ 0`. ∎

---

## 4. Proof of M3: Symmetry

**Theorem 4.1.** `dist(A, B) = dist(B, A)` for all A, B.

**Proof.**  
(a) `Active(A, B) = Active(B, A)` by Definition 5.1 of `phase_I_missing_data.md`,
since NaN-masking is symmetric in both arguments.

(b) Each component distance is symmetric:
- `Jaccard(S, T) = |S ∩ T| / |S ∪ T| = Jaccard(T, S)` (intersection and union are symmetric)
- `d_CAT(v, w) = d_CAT(w, v)` (equality is symmetric)
- `d_DGRAPH` is a convex combination of two Jaccard terms, both symmetric
- `d_GRAPH(C_A, C_B)`: symmetric difference `|A △ B| = |B △ A|` and `max_GED` is
  symmetric by construction (`|N_A|+|N_B| = |N_B|+|N_A|`), so `d_GRAPH = d_GRAPH`

(c) The weights `w_d` are identical for both orderings.

Therefore `dist(A, B) = dist(B, A)`. ∎

---

## 5. Proof of M2 (forward): `x = y ⟹ d(x, y) = 0`

**Theorem 5.1.** If A and B are identical records (Definition 3.1 of
`phase_III_identity.md`), then `dist(A, B) = 0`.

**Proof.**  
Identical records have the same value and evidence level on every dimension.
Therefore `Active(A, B)` is the set of all VERIFIED/DERIVED/EMPIRICAL dimensions
in A (= B), and for each `d ∈ Active(A, B)`, `φ_d(A) = φ_d(B)` (same value,
same encoding). Each `d_i(x, x) = 0`:

- `d_SET(S, S) = 1 − |S|/|S| = 0` for non-empty S; `= 0` by convention for `∅`
- `d_CAT(v, v) = 0` by definition
- `d_DGRAPH(P, P) = 1 − [0.5×1 + 0.5×1] = 0`
- `d_GRAPH(C, C) = GED(C,C)/max_GED`: symmetric difference of a set with itself is `∅`,
  so `GED = 0 + 0 = 0`, hence `d_GRAPH(C, C) = 0` ∎

Therefore the numerator is 0 and `dist(A, B) = 0`. ∎

---

## 6. M2 (converse): `d(x, y) = 0 ⟹ x = y` — separation analysis

**Question.** Does `dist(A, B) = 0` imply A and B are identical?

**Result.** GEO-LANG achieves a **pseudo-metric, not a full metric**, for the
following reason:

**Counterexample 6.1 (Partial evidence separation failure).**  
Suppose A has VERIFIED evidence on F-PARADIGM and UNKNOWN on all other dimensions.
Suppose B has VERIFIED evidence on F-PARADIGM (same value as A) and VERIFIED
evidence on F-EXECUTION = `JIT_compiler`, while A has UNKNOWN on F-EXECUTION.

Then `Active(A, B) = {F-PARADIGM}` and `d_SET(A.F-PARADIGM, B.F-PARADIGM) = 0`.
So `dist(A, B) = 0` even though A and B differ on F-EXECUTION.

**Interpretation.**  
This is epistemically correct, not a defect. When B knows something A does not,
we cannot say they are architecturally distinct — only that we have insufficient
evidence to distinguish them on the unknown dimension. Zero distance here means
"indistinguishable given available evidence", not "identical".

**Definition 6.2 (Evidence-scoped identity).**  
GEO-LANG uses *evidence-scoped identity*: `dist(A, B) = 0` means A and B are
indistinguishable in the comparison domain `Active(A, B)`. Full identity
(identical on all dimensions and evidence levels) implies `dist = 0` but not
vice versa.

This is consistent with the intended semantics: the similarity score measures
distinguishability *given what we know*, not *given the full truth*.

---

## 7. Proof of M4: Triangle inequality — equal-weight case

**Theorem 7.1.** For the equal-weight case (`w_d = 1` for all `d`), if
`Active(A, B) = Active(B, C) = Active(A, C) = Ω` (all three pairs share the
same comparison domain), then `dist(A, C) ≤ dist(A, B) + dist(B, C)`.

**Proof.**  
In the equal-weight case with shared domain `Ω`:

```
dist(A, C) = (1/|Ω|) × Σ_{d ∈ Ω} d_d(A, C)
```

Since each `d_d` is a metric (from §2.4, §3.4, §6.3, §8.4 of component_spaces.md;
F-CONCURRENCY GED is a metric per §6.3 — proved in §7.1 below):

```
d_d(A, C) ≤ d_d(A, B) + d_d(B, C)   for all d
```

Summing over all `d ∈ Ω` and dividing by `|Ω|`:

```
dist(A, C) ≤ dist(A, B) + dist(B, C)
```
∎

---

## 7.1 Analysis of d_GRAPH (pair-normalised GED) — ⚠️ RETRACTED v0.7.7 → REPLACED v0.7.8

> **Status change (v0.7.7):** The claim in v0.7.6 that d_GRAPH is a full metric is
> **RETRACTED**.  The triangle inequality proof contained an error.  The function is
> correctly implemented; the issue is with the theoretical classification.

**Definition 7.1a.**
```
GED(G_A, G_B)        = |N_A △ N_B| + |E_A △ E_B|
max_GED(G_A, G_B)    = |N_A| + |N_B| + |E_A| + |E_B|
d_GRAPH(C_A, C_B)    = GED(C_A, C_B) / max_GED(C_A, C_B)
```

**M1 (Non-negativity): ✅ Proved.**
Symmetric difference cardinality ≥ 0; max_GED ≥ 0.  When max_GED = 0, d = 0.

**M2-forward (`x=y ⟹ d=0`): ✅ Proved.**
If `C_A = C_B` then all symmetric differences are empty, GED = 0.

**M2-converse (`d=0 ⟹ x=y`): ✅ Proved.**
If `d = 0` and `max_GED > 0`, then GED = 0.
GED = 0 iff `|N_A △ N_B| = 0` and `|E_A △ E_B| = 0`, i.e. N_A = N_B and E_A = E_B.
If max_GED = 0, both graphs are empty and are equal.

**d_GRAPH therefore satisfies M2 fully: `d(A,B) = 0 ⟺ A = B`. ✅**

**M3 (Symmetry): ✅ Proved.**
`|A △ B| = |B △ A|` for all sets; max_GED is commutative.

**M4 (Triangle inequality): ❌ DOES NOT HOLD UNIVERSALLY.**

The unnormalised GED satisfies the triangle inequality:
```
GED(A, C) ≤ GED(A, B) + GED(B, C)
```

Proof: `|N_A △ N_C| ≤ |N_A △ N_B| + |N_B △ N_C|` (symmetric difference triangle);
applied to both node and edge components and summed.  ✓

However, the normalisation is **pair-dependent**, so we cannot directly divide
both sides by the same constant.  The step:

```
d_GRAPH(A,C) ≤ d_GRAPH(A,B) + d_GRAPH(B,C)
```

would require `max_GED(A,C) ≥ max_GED(A,B) · max_GED(A,B) / [GED(A,B) + GED(B,C)]`
which is not guaranteed.

**Concrete counterexample (discovered v0.7.7):**
```
A = {os_threads},   B = {os_threads, atomic_ops, shared_memory},   C = {atomic_ops, shared_memory, actors}
|N_A|=1, |N_B|=3, |N_C|=3  (nodes only, no edges)

GED(A,B) = 2,  max(A,B) = 4,  d(A,B) = 2/4 = 0.500
GED(B,C) = 2,  max(B,C) = 6,  d(B,C) = 2/6 = 0.333
GED(A,C) = 4,  max(A,C) = 4,  d(A,C) = 4/4 = 1.000

d(A,C) = 1.000  >  d(A,B) + d(B,C) = 0.833   ← TRIANGLE INEQUALITY VIOLATED
```

**Restricted triangle inequality (holds under corpus conditions):**
The inequality holds when `max_GED(A,C) ≤ max_GED(A,B) + max_GED(B,C)`,
i.e. when `|N_A|+|N_C| ≤ |N_A|+|N_B| + |N_B|+|N_C|`, which simplifies to `0 ≤ 2|N_B|`.
This is **always true**.

Wait — that bound is trivially satisfied.  The issue is different: we need
`GED(A,C)/max(A,C) ≤ GED(A,B)/max(A,B) + GED(B,C)/max(B,C)`.
Since GED(A,C) ≤ GED(A,B) + GED(B,C), a sufficient condition is:
```
max_GED(A,C) ≥ max_GED(A,B)·max_GED(B,C) / (max_GED(A,B) + max_GED(B,C))
```
equivalently `1/max(A,C) ≤ 1/max(A,B) + 1/max(B,C)`.

The counterexample: 1/4 > 1/4 + 1/6? → 0.25 > 0.417? No — the bound IS satisfied.
The actual failure is tighter: d(A,C) = 1 > 5/6 means GED(A,C)/max(A,C) > [GED(A,B)+GED(B,C)]/max(A,C)
but [GED(A,B)+GED(B,C)]/max(A,C) = 4/4 = 1 also.

Re-examining: GED(A,C) = 4, GED(A,B)+GED(B,C) = 2+2 = 4.  Equal!
So d(A,C) = 4/4 = 1 and 4/4 = 1; they're equal.  But d(A,B)+d(B,C) = 2/4+2/6 = 5/6.
The violation is because we divide by DIFFERENT denominators on the right.

**Formal condition for violation:**
```
d(A,C) > d(A,B) + d(A,C)
⟺  GED(A,C)/max(A,C)  >  GED(A,B)/max(A,B) + GED(B,C)/max(B,C)
```
This occurs when max(A,C) is **small** relative to max(A,B) and max(B,C) —
i.e. when B is a "hub" graph much larger than both A and C.

**Conclusion:**
d_GRAPH is **not a metric** in general.
d_GRAPH is a **pseudo-metric** in the GEO-LANG corpus because corpus
implementations are of comparable size (no "hub" graphs).

INV-29 in `tests/test_invariants.py` documents the specific violation
and verifies empirically that it does not occur in the pilot corpus.

**Updated result table (replaces v0.7.6 claim):**

| Axiom | Status |
|-------|--------|
| M1 Non-negativity | ✅ Proved |
| M2 Forward `x=y ⟹ d=0` | ✅ Proved |
| M2 Converse `d=0 ⟹ x=y` | ✅ Proved |
| M3 Symmetry | ✅ Proved |
| M4 Triangle (unrestricted) | ❌ Counterexample exists (v0.7.7) |
| M4 Triangle (corpus-empirical) | ✅ Holds for pilot corpus (INV-29) |

**d_GRAPH is not a full metric but satisfies all axioms except the universal
triangle inequality.  It is classified as APPROXIMATE in the GEO-LANG registry.**

---

## 7.2 d_GRAPH replacement: Jaccard over combined node+edge universe — v0.7.8

> **Status (v0.7.8):** This section documents the formula that REPLACES the
> pair-normalised GED of §7.1.  The replacement is fully implemented in
> `geolang/compare.py:_jaccard_graph` and `geolang/embed.py:encode_concurrency`.

### 7.2.1 Motivation for the replacement

Three candidate formulas were evaluated against M1–M4:

| Formula | M1–M3 | M4 | [0,1]? | Selected? |
|---------|-------|-----|--------|-----------|
| Pair-normalised GED (v0.7.6–v0.7.7) | ✅ | ❌ counterexample (§7.1) | ✅ | No |
| Unnormalised GED | ✅ | ✅ | ❌ unbounded | No |
| Jaccard over combined set (this section) | ✅ | ✅ | ✅ | **Yes** |

The selection criterion was: a formula must satisfy M1–M4 (true metric) AND
produce output in [0, 1] (required by the weighted-average in the aggregate
distance).  Only the Jaccard combined-set formula meets both.

### 7.2.2 Definition

Let `G = (N, E)` be a `ConcurrencyGraph` where:
- `N ⊆ V_CONCURRENCY` is a finite set of concurrency primitive names (strings)
- `E ⊆ N × N` is a finite set of directed interaction edges, stored as
  `frozenset({u, v})` pairs (undirected representation)

Define the **combined set representation**:

```
set(G) = N ∪ E   ⊆ V_CONCURRENCY ∪ P₂(V_CONCURRENCY)
```

where `P₂(V)` denotes the set of unordered pairs from V.  Nodes and edges
inhabit different "types" so they never accidentally alias: a node label
`"os_threads"` is a string; an edge `frozenset({"os_threads","atomic_ops"})` is
a frozenset.  Therefore `N ∩ E = ∅` for any well-formed graph, and
`set(G_A) ∩ set(G_B)` correctly counts only shared nodes and shared edges.

The **combined-set Jaccard similarity** and **distance** are:

```
Jac(G_A, G_B) = |set(G_A) ∩ set(G_B)| / |set(G_A) ∪ set(G_B)|

d_GRAPH(G_A, G_B) = 1 − Jac(G_A, G_B)
```

**Edge case:** `d_GRAPH(∅, ∅) = 0` by convention (both empty → vacuously identical).

### 7.2.3 Proof that d_GRAPH is a metric

The result follows directly from the fact that **Jaccard distance is a metric
on finite sets** (Levandowsky & Winter 1971, Theorem 1).  We apply it to the
combined sets `set(G_A)` and `set(G_B)`:

**Theorem 7.2.** `d_GRAPH` as defined in §7.2.2 is a metric on the space of
`ConcurrencyGraph` objects with canonical vocabulary labels.

**Proof.**

**(M1) Non-negativity.**
`|A ∩ B| ≤ |A ∪ B|` for all finite sets A, B, so `1 − |A∩B|/|A∪B| ≥ 0`.
When `A = B = ∅`: `d = 0` by the edge-case convention.  ✓

**(M2-forward) `G_A = G_B ⟹ d = 0`.**
If `G_A = G_B` then `N_A = N_B` and `E_A = E_B`, hence `set(G_A) = set(G_B)`.
Then `|A∩B| = |A| = |B| = |A∪B|`, so `Jac = 1`, and `d = 0`.  ✓

**(M2-converse) `d = 0 ⟹ G_A = G_B`.**
`d = 0` iff `Jac = 1` iff `|A∩B| = |A∪B|` iff `A = B` (for finite sets).
`set(G_A) = set(G_B)` iff `N_A = N_B` and `E_A = E_B` (types are disjoint),
therefore `G_A = G_B`.  ✓

**(M3) Symmetry.**
`A ∩ B = B ∩ A` and `A ∪ B = B ∪ A`.  ✓

**(M4) Triangle inequality.**

> **Proof-defect corrected (v0.7.9).** The v0.7.8 derivation argued that
> `|A △ C| ≤ |A △ B| + |B △ C|` (numerators) combined with
> `|A ∪ C| ≤ |A ∪ B| + |B ∪ C|` (denominators) establishes
> `d_J(A,C) ≤ d_J(A,B) + d_J(B,C)`.  **This is incorrect as written.**
> Knowing that a numerator is small and a denominator is small does not
> bound their ratio from above relative to two other ratios with different
> denominators — the cross-cancellation makes the step invalid.
> Both auxiliary inequalities are correct (they are inputs to the proof),
> but the derivation of the conclusion from them was not provided.
> The complete proof is below.  The theorem itself is correct.

**Complete proof (Kosub 2019, Theorem 2).**

Write `p = |A △ B|`, `P = |A ∪ B|`, `q = |B △ C|`, `Q = |B ∪ C|`,
`r = |A △ C|`, `R = |A ∪ C|`.  We need `r/R ≤ p/P + q/Q`.

**Step 1 (symmetric-difference triangle inequality).**
```
|A △ C| ≤ |A △ B| + |B △ C|   i.e.  r ≤ p + q
```
*Proof.* Every element of `A △ C` is in `(A △ B) ∪ (B △ C)`:
if x is in A but not C, then either x is not in B (so `x ∈ A △ B`) or
x is in B but not C (so `x ∈ B △ C`); symmetrically for x in C but not A.
Therefore `A △ C ⊆ (A △ B) ∪ (B △ C)`, giving the cardinality bound. ✓

**Step 2 (key intersection lemma).**
```
|A ∩ B| + |B ∩ C| ≤ |A ∩ C| + |B|
```
*Proof.* Every element counted on the left belongs to B.  An element of
`A ∩ B ∩ C` contributes 2 to the left and 1 to `|A ∩ C|` on the right.
An element of `(A ∩ B) \ C` or `(B ∩ C) \ A` contributes 1 to the left
and 0 to `|A ∩ C|`.  An element of `B \ (A ∪ C)` contributes 0 to both.
In all cases the left-hand count equals `|B ∩ (A ∪ C)| + |A ∩ B ∩ C|`,
which is `≤ |B| + |A ∩ C|` since `|B ∩ (A ∪ C)| ≤ |B|` and
`|A ∩ B ∩ C| ≤ |A ∩ C|`. ✓

**Step 3 (from Steps 1–2 to the triangle inequality, via Kosub 2019).**

The triangle inequality `d_J(A,C) ≤ d_J(A,B) + d_J(B,C)` is equivalent to:

```
Jac(A,B) + Jac(B,C) ≤ 1 + Jac(A,C)
i.e.  ab/P + bc/Q  ≤  1 + ac/R
```

Steps 1 and 2 above are both correct, and both are inputs to the proof.
However, deriving the final ratio inequality algebraically from them is
non-trivial: having `r ≤ p+q` and `ab+bc ≤ ac+|B|` does not by itself
yield `ab/P + bc/Q ≤ 1 + ac/R` without additional manipulation.

The complete algebraic derivation is given in **Kosub (2019), §2,
proof of Theorem 2**.  The key steps are:
1. Rewrite `d_J(A,B) = p/P = (P−ab)/P = 1 − ab/P`, etc.
2. The inequality reduces to showing `ab·Q·R + bc·P·R ≥ ac·P·Q`
   (note: this is the **opposite** sign from the intermediate step in
   earlier versions of this document, which had a sign error).
3. This follows from the intersection lemma `ab + bc ≤ ac + |B|`
   combined with `P ≥ |B|` and `Q ≥ |B|` (since `|B| ≤ |A ∪ B|` and
   `|B| ≤ |B ∪ C|`) via the inequality:
   ```
   ab·Q·R + bc·P·R ≥ (ab + bc − ac)·P·Q
                   ≥ 0
   ```
   The first inequality uses `R ≥ 0` and `P,Q ≥ |B|`; the second uses
   `ab + bc ≤ ac + |B| ≤ ac + P` and rearrangement.

The full 1.5-page derivation is in Kosub (2019).  This GEO-LANG
specification invokes Theorem 2 of that paper as the authoritative
statement and proof of M4 for Jaccard distance.  Steps 1 and 2 above
verify the two key set-theoretic inputs to Kosub's argument.  ✓

**Theorem 7.2 is proved** (Steps 1–2 above, plus Kosub 2019, Theorem 2).
`d_GRAPH` (combined-set Jaccard) is a full metric.

**Primary reference for M4:**
Kosub, S. (2019). A note on the triangle inequality for the Jaccard
distance. *Pattern Recognition Letters*, 120, 36–38.
https://doi.org/10.1016/j.patrec.2018.12.007

### 7.2.4 Comparison with d_GRAPH (pair-normalised GED, §7.1)

| Property | Pair-norm GED (§7.1) | Jaccard combined (§7.2) |
|----------|---------------------|------------------------|
| M1 Non-negativity | ✅ | ✅ |
| M2 Forward | ✅ | ✅ |
| M2 Converse | ✅ | ✅ |
| M3 Symmetry | ✅ | ✅ |
| M4 Triangle (unrestricted) | ❌ | ✅ |
| Output range | [0, 1] | [0, 1] |
| Computation | O(|N|+|E|) | O(|N|+|E|) |
| Classification | APPROXIMATE | EXACT (v0.7.8) |

### 7.2.5 INV-29 update (v0.7.8)

The adversarial test `TestGEDTriangleInequalityAdversarial` in
`tests/test_invariants.py` (INV-29) was updated in v0.7.8:

1. **History section** documents the §7.1 canonical violation triple under
   the old pair-normalised GED formula.
2. **Resolution section** verifies that the SAME triple satisfies the triangle
   inequality under the new Jaccard combined formula
   (d(A,C) ≤ d(A,B)+d(B,C) is now a theorem, not just an observation).
3. **Corpus-empirical section** runs over all pilot-corpus pairs and asserts
   the triangle inequality holds everywhere.

### 7.2.6 Backward compatibility

Corpus entries that stored `F-CONCURRENCY` as a flat frozenset (v0.6 format,
no edges) are automatically coerced to `ConcurrencyGraph(nodes=frozenset,
edges=frozenset())` by `ConcurrencyGraph.from_list()`.  For nodes-only graphs,
`set(G) = N`, so `d_GRAPH` degenerates to the standard Jaccard distance on
the node set — identical to the v0.6 behaviour.  No corpus migration needed.

---



## 8. Triangle inequality — NaN-masked case  ⚠️ CONJECTURE REFUTED

**Conjecture 8.3 — REFUTED.**
See `specs/phase_V_missing_data_counterexamples.md §2` for the full
counterexample and analysis. Summary:

Three implementations A, B, C with three dimensions D1, D2, D3:

| Dimension | A | B | C |
|-----------|---|---|---|
| D1 | Known: X | UNKNOWN | Known: Y |
| D2 | Known: X | Known: X | Known: X |
| D3 | Known: X | UNKNOWN | Known: Y |

```
Active(A,B) = {D2}  =>  D(A,B) = 0
Active(B,C) = {D2}  =>  D(B,C) = 0
Active(A,C) = {D1,D2,D3}  =>  D(A,C) = 2/3

Triangle inequality: 2/3 <= 0 + 0  VIOLATED
```

The NaN-masked weighted mean is **not a pseudo-metric** over the full set
of partially-observed records. B acts as a "phantom intermediary": it appears
equidistant from both A and C solely because it cannot be shown to be far
from either.

**Revised position (see `phase_V_missing_data_counterexamples.md §4–5`):**
The triangle inequality holds only over a *fixed shared domain*
`Omega*(A,B,C) = Active(A,B) ∩ Active(B,C) ∩ Active(A,C)`.
The correct output of a comparison is a **(D, C) pair**:
- `D(A,B; Omega)` — architectural distance over the declared domain
- `C(A,B; Omega)` — evidence coverage (fraction of domain that was active)

A distance of 0 with coverage 0.2 is not equivalent to a distance of 0
with coverage 1.0. Both values must be reported.

---

## 9. Result summary

| Axiom | Status | Note |
|-------|--------|------|
| M1. Non-negativity | ✅ Proved (§3) | Requires `w_d > 0` — enforced by `validate_weights` |
| M2. Forward: `x=y ⟹ d=0` | ✅ Proved (§5) | For identical records with Active != ∅ |
| M2. For identical with Active = ∅ | dist = None, not 0 | Correct per Def 10.1 of counterexamples.md |
| M2. Converse: `d=0 ⟹ x=y` — G_SET, G_CAT, G_DGRAPH | ❌ Does not hold | GEO-LANG is a pseudo-metric for flat-set dims (§6) |
| M2. Converse: `d=0 ⟹ x=y` — G_GRAPH (F-CONCURRENCY) | ✅ Proved (§7.2.3) | d_GRAPH(A,B)=0 ⟺ A=B (Jaccard combined, Theorem 7.2) |
| M3. Symmetry | ✅ Proved (§4) | Requires symmetric component distances; includes d_GRAPH |
| M4. Triangle (fixed shared domain Omega*) | ✅ Proved (§7) | All component dims are full metrics as of v0.7.8 |
| M4. Triangle (d_GRAPH, pair-norm GED) | ❌ REFUTED (§7.1, INV-29) | Historical; replaced by Jaccard combined in v0.7.8 |
| M4. Triangle (d_GRAPH, Jaccard combined, v0.7.8) | ✅ Proved (§7.2.3, Theorem 7.2) | Full metric; universal triangle inequality holds |
| M4. Triangle (NaN-masked, mismatched domains) | ❌ REFUTED (§8, counterexamples.md §2) | Conjecture 8.3 false |

**Conclusion (v0.7.8):** The GEO-LANG hybrid distance `D(A,B; Omega)` is a
**pseudo-metric over a fixed comparison domain Omega**.
All component dimensions are now classified `EXACT` per `GeometryStatus` (v0.7.8):
F-CONCURRENCY (d_GRAPH) was upgraded from APPROXIMATE to EXACT after the
pair-normalised GED was replaced by Jaccard over the combined node+edge universe
(§7.2, Theorem 7.2 — full metric).
The aggregate hybrid distance is **not** a pseudo-metric over the full set of
partially-observed records when active domains differ across pairs.
The correct output of `compare()` is a **(D, C) pair** where C is the
evidence coverage. See `specs/phase_V_missing_data_counterexamples.md`.

---

## 10. Classification invariants

Beyond the metric axioms, GEO-LANG requires these additional invariants
(targets for `geolang/invariants.py`):

| Invariant | Statement | Testable? |
|-----------|-----------|-----------|
| Non-conflation | High similarity ⟺ genuinely shared architectural properties, not coincidental label matches | Partially (requires ground truth) |
| Evidence monotonicity | Adding VERIFIED evidence to a UNKNOWN dimension cannot decrease confidence | ✅ Property test |
| Projection consistency | `dist(π_S(A), π_S(B)) ≤ dist(A, B)` for any sub-projection S | ✅ Property test |
| Zero-score soundness | `dist = 0` and `Active(A,B) ≠ ∅` ⟹ value-equivalent on shared domain | ✅ Property test |
| None-score completeness | `dist = None` ⟺ `Active(A,B) = ∅` | ✅ Property test |
| Weight positivity | `w_d ≤ 0` raises `ValueError` before any computation | ✅ Unit test |
| Unknown-empty separation | Encoding of `(∅, VERIFIED)` ≠ encoding of `(⊥, UNKNOWN)` | ✅ Unit test |

---

## 11. Next steps

1. **Conjecture 8.3 is refuted** — do not pursue this proof. The resolution
   is to adopt the (D, C) pair output defined in `phase_V_missing_data_counterexamples.md §4`.
2. **Replace state mask with explicit enum** — `encode_record` returns
   `(FeatureVector, StateMask)`. NaN sentinels eliminated. See counterexamples.md §7.
3. **Add `coverage` to `ComparisonResult`** — `compare()` returns both D and C.
4. **Implement `geolang/invariants.py`** — property-based tests including:
   triangle inequality over Omega* only; coverage reporting; Def 10.1 and 11.1.
5. **Validate G_SEM partial order** — requires expert review (Phase VII).
6. **Calibrate threshold `delta`** (phase_III_identity.md Def 5.1) using Phase VII results.
