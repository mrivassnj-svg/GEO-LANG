# GEO-LANG — Missing-Data Counterexample and Revised Distance Proposal

**Document status:** Draft v0.1  
**Phase:** V (Classification Invariants and Proofs)  
**Supersedes:** §8 (Conjecture 8.3) of `specs/phase_V_metric_proof.md`  
**Depends on:** `specs/phase_I_missing_data.md`, `specs/phase_V_metric_proof.md`

---

## 1. The refuted conjecture

`specs/phase_V_metric_proof.md` §8 stated:

> **Conjecture 8.3.** The NaN-masked weighted mean distance satisfies the
> triangle inequality whenever each component distance is a metric and all
> weights are positive.

This conjecture is **false**. A concrete counterexample follows.

---

## 2. Counterexample

**Setup.** Three implementations A, B, C. Three dimensions D1, D2, D3.
All dimensions have equal weight 1. Component distance is the discrete metric
(`d(x, y) = 0` if `x = y`, else `1`).

| Dimension | A | B | C |
|-----------|---|---|---|
| D1 | Known: X | UNKNOWN | Known: Y |
| D2 | Known: X | Known: X | Known: X |
| D3 | Known: X | UNKNOWN | Known: Y |

**Comparisons:**

```
Active(A, B) = {D2}          (D1 and D3 are UNKNOWN for B)
Active(B, C) = {D2}          (same)
Active(A, C) = {D1, D2, D3}  (all three known for both)
```

**Distances:**

```
D(A, B) = d_D2(A, B) / 1 = d(X, X) / 1 = 0 / 1 = 0
D(B, C) = d_D2(B, C) / 1 = d(X, X) / 1 = 0 / 1 = 0
D(A, C) = [d_D1(A,C) + d_D2(A,C) + d_D3(A,C)] / 3
        = [d(X,Y) + d(X,X) + d(X,Y)] / 3
        = [1 + 0 + 1] / 3
        = 2/3
```

**Triangle inequality check:**

```
D(A, C) ≤ D(A, B) + D(B, C)
  2/3   ≤    0    +    0
  2/3   ≤    0         ✗  VIOLATED
```

**Conclusion.** Conjecture 8.3 is false. The NaN-masked weighted mean is
**not a pseudo-metric** over the full set of partially-observed records.

---

## 3. Why the proof in §7 does not extend

The proof in `phase_V_metric_proof.md §7` assumed
`Active(A, B) = Active(B, C) = Active(A, C) = Ω` (a single shared domain).
Under that condition, every dimension contributes identically to all three
distances and the triangle inequality follows directly from the per-component
inequalities.

The counterexample shows that when active domains differ, B's missing
dimensions allow it to appear closer to both A and C than A and C are to
each other. B acts as a "phantom intermediary" — close to everyone because
it cannot be shown to be far from anyone.

This is not a defect in the component-space definitions. It is a structural
problem with treating the NaN-masked mean as a single distance function.

---

## 4. The revised proposal: separating distance from coverage

The fix is to stop treating the NaN-masked mean as a single number and
instead report two quantities for every pair:

**Definition 4.1 (Architectural distance D).**  
Given a fixed, explicitly declared *comparison domain* Ω ⊆ DimensionID:

```
D(A, B; Ω) = Σ_{d ∈ Ω, Active(A,B)} w_d × d_i(A_d, B_d)
             ─────────────────────────────────────────────
                       Σ_{d ∈ Ω, Active(A,B)} w_d
```

`D(A, B; Ω)` is `None` when no dimension in Ω is active for the pair.

**Definition 4.2 (Evidence coverage C).**

```
C(A, B; Ω) = Σ_{d ∈ Active(A,B) ∩ Ω} w_d
             ─────────────────────────────
                    Σ_{d ∈ Ω} w_d
```

`C(A, B; Ω) ∈ [0, 1]`. `C = 1` means all dimensions in Ω were comparable.
`C = 0` means no dimensions were comparable (and `D = None`).

**Definition 4.3 (Comparison result).**  
A GEO-LANG comparison always returns the pair `(D, C)`:

```
compare(A, B; Ω) = (D(A, B; Ω), C(A, B; Ω))
```

A distance of `0` with coverage `0.2` is **not** presented as equivalent to
a distance of `0` with coverage `1.0`. The first is "indistinguishable on the
5% of architecture we could compare"; the second is "indistinguishable on
everything we care about."

---

## 5. Triangle inequality under the revised proposal

**Theorem 5.1.** For a *fixed comparison domain* Ω and a *fixed active set*
(i.e. all three pairs A–B, B–C, A–C are compared over the same Ω and all
dimensions in Ω are active for all three pairs):

```
D(A, C; Ω) ≤ D(A, B; Ω) + D(B, C; Ω)
```

**Proof.** Identical to `phase_V_metric_proof.md §7`. ∎

**Corollary 5.2 (The triangle inequality holds when stated correctly).**  
The counterexample in §2 is not a violation of this theorem because B's active
set for D1 and D3 is empty. Under the revised proposal, comparing (A, B) and
(B, C) with Ω = {D1, D2, D3} would exclude D1 and D3 from B's comparisons and
yield `C(A, B) = 1/3` and `C(B, C) = 1/3`, making explicit that those two
comparisons are only partial. The triangle inequality is then stated only over
the sub-domain where all three pairs are fully comparable.

**Definition 5.3 (Metric-valid domain).**  
Given three implementations A, B, C, the *metric-valid domain* is:

```
Ω*(A, B, C) = Active(A, B) ∩ Active(B, C) ∩ Active(A, C)
```

The triangle inequality `D(A, C; Ω*) ≤ D(A, B; Ω*) + D(B, C; Ω*)` holds
(by Theorem 5.1 applied to the shared domain `Ω*`).

---

## 6. What this means for the existing v0.6 implementation

The v0.6 `compare.py` `score` property computes the NaN-masked equal-weight
mean. This is the `D` component of Definition 4.1 — it already implements the
architectural distance correctly over the active set. What it does not report
is `C`.

**Required changes for v0.7:**

1. `ComparisonResult` must expose `coverage` (the C value) alongside `score`
   (the D value).
2. `print_report` must display both values so that a coverage of 0.2 is not
   silently presented as a full comparison.
3. The documentation (READMEs, spec documents) must replace all descriptions
   of `score` as a "similarity" with "(D, C) pair" or "distance with coverage".
4. The triangle inequality must only be claimed over `Ω*(A, B, C)`, not over
   the full set of all partially-observed pairs.

The existing test suite (174 tests) does not test coverage values and does not
assert triangle-inequality properties. These must be added to `invariants.py`.

---

## 7. NOT_APPLICABLE in the active-domain definition

`phase_I_missing_data.md §4` states that NOT_APPLICABLE dimensions must
produce "a distinct sentinel sub-vector". However, `phase_I_missing_data.md §5`
defines `Active(A, B)` to exclude only NaN positions.

**Defect:** If NOT_APPLICABLE is encoded as a non-NaN sentinel (e.g. `-1`),
it would enter distance computations, producing a meaningless distance between
a NaN position and a `-1` position.

**Resolution (Definition 7.1):**  
Evidence state must be tracked through an explicit *state mask*, not a numeric
sentinel. The state mask is a parallel structure to the feature vector:

```
phi(I)       : DimensionID → FeatureVector  (numeric encoding)
mask(I)      : DimensionID → EvidenceState  (PRESENT | UNKNOWN | NOT_APPLICABLE)
```

where `EvidenceState` is an enum, not a float. The active-domain definition is:

```
Active(A, B) := { d : mask(A)[d] = PRESENT ∧ mask(B)[d] = PRESENT }
```

This separates the evidence state from the numeric computation entirely.
A PRESENT entry with value `0.0` (known-empty set) is distinguishable from
a UNKNOWN entry because the mask says PRESENT, not because the vector is 0 vs NaN.

**Consequence for `embed.py`:**  
`encode_record` must return `(FeatureVector, StateMask)`, not a single vector
with NaN sentinels. The `distance` function must accept two `(vector, mask)` pairs.

---

## 8. Revised encoding contract

| State | phi(I)[d] | mask(I)[d] | Enters Active(A,B)? |
|-------|-----------|-----------|---------------------|
| VERIFIED / DERIVED / EMPIRICAL (non-empty) | Appropriate encoding | PRESENT | Yes |
| VERIFIED known-empty | Zero sub-vector | PRESENT | Yes |
| INFERRED (default excluded) | Zero sub-vector | UNKNOWN | No |
| INFERRED (include_inferred=True) | Appropriate encoding | PRESENT | Yes |
| UNKNOWN | Zero sub-vector | UNKNOWN | No |
| NOT_APPLICABLE | Zero sub-vector | NOT_APPLICABLE | No |
| CONFLICTING | Zero sub-vector | UNKNOWN | No |

**Invariant 8.1:** `Active(A, B)` is determined entirely by the state mask,
never by the numeric value of `phi(I)[d]`. No numeric value distinguishes
PRESENT from UNKNOWN.

---

## 9. Corrected state count

`phase_I_missing_data.md §2` heading reads "five distinct data states" but
lists six categories:

1. Known with evidence (VERIFIED, DERIVED, EMPIRICAL)
2. Provisional (INFERRED)
3. Known empty (VERIFIED empty set)
4. Absent — unknown (UNKNOWN)
5. Absent — inapplicable (NOT_APPLICABLE)
6. Contradicted (CONFLICTING)

**Correction:** There are **six** distinct data states. The heading "five" was
a counting error. `phase_I_missing_data.md §2` is updated via this document.
The state mask enum has four values: `{PRESENT, UNKNOWN, NOT_APPLICABLE, CONFLICTING}`,
where PRESENT covers cases 1, 2 (opt-in), and 3 from the list above.

---

## 10. Identity vs incomparable-pair contradiction

`phase_III_identity.md §3` defines identical records as having `dist(A, B) = 0`.
`phase_I_missing_data.md §5.2` defines `dist(A, B) = None` when
`Active(A, B) = ∅`.

**Contradiction:** Two identical records where every dimension is UNKNOWN would
have `Active(A, B) = ∅` and therefore `dist = None` under the missing-data
definition, but `dist = 0` under the identity definition.

**Resolution (Definition 10.1):**  
The identity relation is defined on the *syntactic structure* of records, not
on their distance. Identity is checked by direct equality of values and evidence
levels, not by computing a distance. The distance function is undefined (None)
when there is nothing to compare, and this is correct — two records that are
both UNKNOWN on everything are syntactically identical (if their values and
levels match) but metrically incomparable.

**Revised rule:**
```
dist(A, B) = 0    ⟺   A and B are value-equivalent AND Active(A, B) ≠ ∅
dist(A, B) = None ⟺   Active(A, B) = ∅   (regardless of syntactic identity)
```

Identical records with no comparable dimensions receive `dist = None`.
This is epistemically correct: without evidence, we cannot measure distance,
even between records we know to be syntactically identical.

---

## 11. Non-vacuous value-equivalence

`phase_III_identity.md §4.1` defines value-equivalence as agreement on all
comparable dimensions. If neither record has any comparable dimension, the
definition is vacuously satisfied.

**Defect:** Two completely UNKNOWN records would be value-equivalent under
this definition, even if they represent completely different implementations.

**Resolution (Definition 11.1):**  
Value-equivalence requires a **non-empty** shared comparison domain:

```
value_equivalent(A, B) :=
    Active(A, B) ≠ ∅
    ∧ ∀ d ∈ Active(A, B) : A_d.value = B_d.value
```

Two records with no active dimensions are **incomparable**, not equivalent.

---

## 12. Summary of changes required

| Document | Change |
|----------|--------|
| `phase_V_metric_proof.md §8` | Withdraw Conjecture 8.3; mark as REFUTED; link here |
| `phase_V_metric_proof.md §9` | Update result table: NaN-masked triangle inequality is false in general |
| `phase_I_missing_data.md §2` | Correct "five" to "six" states |
| `phase_I_missing_data.md §4` | Replace NaN sentinel with state mask (Def 7.1 above) |
| `phase_I_missing_data.md §5` | Update Active-domain definition to use state mask |
| `phase_III_identity.md §3` | Clarify that dist=0 requires Active ≠ ∅ |
| `phase_III_identity.md §4` | Add Active ≠ ∅ requirement to value-equivalence (Def 11.1) |
| `phase_IV_hybrid_geometry.md §2.3` | Replace single dist() with (D, C) pair (Def 4.1–4.3) |
| `geolang/embed.py` | `encode_record` returns `(FeatureVector, StateMask)` pair |
| `geolang/compare.py` | `ComparisonResult.coverage` property (the C value) |
| `geolang/invariants.py` (new) | Test triangle inequality only over Ω*; test coverage reporting; test Def 10.1 and 11.1 |

---

## 13. What is now proved and what remains open

| Claim | Status |
|-------|--------|
| Conjecture 8.3 (unrestricted NaN-masked triangle inequality) | ❌ **REFUTED** (§2 counterexample) |
| Triangle inequality over fixed shared domain Ω* | ✅ Proved (Theorem 5.1) |
| Non-negativity of D(A, B; Ω) | ✅ Proved (inherits from phase_V_metric_proof.md §3) |
| Symmetry of D(A, B; Ω) | ✅ Proved (inherits from §4) |
| D(A, B; Ω) = 0 for identical records (with Active ≠ ∅) | ✅ Proved |
| D(A, B; Ω) = None for identical records (Active = ∅) | ✅ Correct by Definition 10.1 |
| State mask approach eliminates NaN/NOT_APPLICABLE confusion | ✅ Correct by construction |
| Non-vacuous value-equivalence (Def 11.1) | ✅ Correct by definition |
| Coverage C(A, B; Ω) ∈ [0, 1] | ✅ Trivially |
| Appropriate weight function for D (sensitivity analysis) | 🔵 Open — Phase V deliverable |
