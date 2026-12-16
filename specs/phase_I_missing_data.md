# GEO-LANG — Formal Treatment of Missing and Indeterminate Data

**Document status:** Draft v0.1  
**Phase:** I (Formal Mathematical Foundation)  
**Implements:** `GEO-LANG_v0_6/geolang/evidence.py` — `EvidenceLevel`, `Annotated`

---

## 1. Motivation

A similarity or distance function defined only over fully-known feature values
is not useful for real language corpora. Evidence is always partial:
implementations are under-documented, sources disagree, or a feature genuinely
does not apply. Any metric that ignores this produces false precision.

GEO-LANG therefore distinguishes **six distinct data states** for every
feature value. These states are not interchangeable. Conflating them produces
measurement errors that propagate silently through downstream comparisons.

---

## 2. The six data states

| State | `EvidenceLevel` | Stored value | Comparable by default |
|-------|----------------|-------------|----------------------|
| Known with evidence | VERIFIED, DERIVED, EMPIRICAL | Non-null feature value | Yes |
| Provisional | INFERRED | Non-null feature value | No (opt-in only) |
| Known empty | VERIFIED (empty set) | `frozenset()` | Yes |
| Absent — unknown | UNKNOWN | `None` | No |
| Absent — inapplicable | NOT_APPLICABLE | `None` | No |
| Contradicted | CONFLICTING | `None` + `conflicting_values` list | No |

### 2.1 Known empty vs UNKNOWN

This distinction is the most critical invariant in the evidence model.

Let `D` be a set-valued dimension and `I` an implementation.

- **Known empty:** the investigation found evidence that `D(I) = ∅`.  
  For example: `F-CONCURRENCY(SWI-Prolog base) = {}` with VERIFIED evidence
  means "SWI-Prolog has no concurrency primitives in the base image" — a
  substantive, citable claim.
  
- **UNKNOWN:** no investigation has been performed, or investigation was
  inconclusive.  
  `F-CONCURRENCY(SWI-Prolog base) = None` with UNKNOWN means "we do not know
  whether it has concurrency primitives."

These produce identical encoding vectors if UNKNOWN → zero sub-vector.
They must not. See §4 for the encoding rule.

### 2.2 NOT_APPLICABLE

`NOT_APPLICABLE` means the dimension's question is ill-formed for this
implementation.

Example: `F-EXECUTION` for a pure specification (ISO C, Haskell 2010) has no
answer — a specification does not execute. `NOT_APPLICABLE` is not a kind of
UNKNOWN; it carries different semantics. It must never be encoded as zero.

### 2.3 CONFLICTING

`CONFLICTING` means two or more authoritative sources make incompatible claims
about the same feature value. The `conflicting_values` list records each claim
with its source.

A CONFLICTING entry does not represent uncertainty about measurement — it
represents a genuine documented disagreement. It is excluded from comparisons
because including either value would arbitrarily take a side.

Resolution paths: (a) add more evidence to decide, (b) promote to INFERRED
with the best-supported interpretation, (c) treat the dimension as UNKNOWN.

### 2.4 INFERRED

INFERRED values are plausible interpretations not yet backed by a citable
primary source. They are excluded from default comparisons because mixing
verified and provisional evidence without labelling produces misleadingly
confident scores.

They are included when `include_inferred=True` is passed to `compare()`.
This opt-in mechanism forces the caller to acknowledge the epistemic risk.

---

## 3. Formal definitions

Let `Ω` be the set of all possible feature values for a given dimension.

**Definition 3.1 (Annotated value).**  
An annotated value is a pair `a = (v, L)` where:
- `v ∈ Ω ∪ {⊥}` is the feature value (`⊥` denotes the absent sentinel)
- `L ∈ {VERIFIED, DERIVED, EMPIRICAL, INFERRED, UNKNOWN, NOT_APPLICABLE, CONFLICTING}`

The constraints are:
- `L ∈ {UNKNOWN, NOT_APPLICABLE}` ⟹ `v = ⊥`
- `L = CONFLICTING` ⟹ `v = ⊥` and `conflicting_values` is non-empty
- `L ∈ {VERIFIED, DERIVED, EMPIRICAL, INFERRED}` ⟹ `v ≠ ⊥`

**Definition 3.2 (Comparability predicate).**  
An annotated value `a = (v, L)` is *comparable* under parameter `include_inferred ∈ {true, false}` iff:

```
comparable(a, include_inferred) :=
    L ∈ {VERIFIED, DERIVED, EMPIRICAL}
    ∨ (L = INFERRED ∧ include_inferred = true)
```

**Definition 3.3 (Known-empty value).**  
For a set-valued dimension, the annotated value `(∅, VERIFIED)` is called
*known empty*. It is distinct from `(⊥, UNKNOWN)`:
- `(∅, VERIFIED)` is comparable and contributes to distance computations
- `(⊥, UNKNOWN)` is not comparable and must be excluded

**Definition 3.4 (Comparison domain).**  
Given two implementations A and B and a parameter `p = include_inferred`, the
*comparison domain* for a dimension `d` is:

```
Comparable(d, A, B, p) := comparable(A.d, p) ∧ comparable(B.d, p)
```

The aggregate score is computed only over dimensions in the comparison domain.

---

## 4. Encoding rules for the geometric embedding

These rules apply to `encode_record` in `embed.py` (Phase IV implementation).

**Revised rule (see `specs/phase_V_missing_data_counterexamples.md §7`):**
Evidence state must be tracked through an explicit *state mask*, not numeric
sentinel values. `encode_record` returns a `(FeatureVector, StateMask)` pair.
The `StateMask` is an enum-valued parallel structure — not a float — so that
`Active(A, B)` is determined entirely by the mask, never by the numeric value.

```
phi(I)   : DimensionID -> FeatureVector   (numeric encoding, zeros everywhere)
mask(I)  : DimensionID -> EvidenceState   (PRESENT | UNKNOWN | NOT_APPLICABLE)

Active(A, B) := { d : mask(A)[d] = PRESENT and mask(B)[d] = PRESENT }
```

| State | phi(I)[d] | mask(I)[d] | Enters Active(A,B)? |
|-------|-----------|-----------|---------------------|
| VERIFIED / DERIVED / EMPIRICAL (non-empty) | Appropriate encoding | PRESENT | Yes |
| VERIFIED known-empty | Zero sub-vector | PRESENT | Yes |
| INFERRED (default excluded) | Zero sub-vector | UNKNOWN | No |
| INFERRED (include_inferred=True) | Appropriate encoding | PRESENT | Yes |
| UNKNOWN | Zero sub-vector | UNKNOWN | No |
| NOT_APPLICABLE | Zero sub-vector | NOT_APPLICABLE | No |
| CONFLICTING | Zero sub-vector | UNKNOWN | No |

**Critical invariant:** `Active(A, B)` is determined by the mask only.
No numeric value in `phi(I)` distinguishes PRESENT from UNKNOWN.
A known-empty feature (zero vector, PRESENT) is distinguishable from
UNKNOWN (zero vector, UNKNOWN) because the mask differs, not the vector.

---

## 5. Distance over partial evidence — revised definitions

**Revised definitions (see `specs/phase_V_missing_data_counterexamples.md §4–5`):**
The NaN-masked single distance is not a pseudo-metric when active domains
differ across pairs (counterexample in `phase_V_missing_data_counterexamples.md §2`).
The correct output is a **(D, C) pair**.

**Definition 5.1 (State-mask active domain).**
Using the `(phi, mask)` pair from §4:

```
Active(A, B) := { d : mask(A)[d] = PRESENT and mask(B)[d] = PRESENT }
```

**Definition 5.2 (Architectural distance D).**
Given a declared comparison domain Omega:

```
D(A, B; Omega) = sum_{d in Active(A,B) ∩ Omega} w_d * d_i(A_d, B_d)
                 ─────────────────────────────────────────────────────
                           sum_{d in Active(A,B) ∩ Omega} w_d
```

`D(A, B; Omega) = None` when `Active(A, B) ∩ Omega = ∅`.

**Definition 5.3 (Evidence coverage C).**

```
C(A, B; Omega) = sum_{d in Active(A,B) ∩ Omega} w_d
                 ─────────────────────────────────────
                           sum_{d in Omega} w_d
```

`C(A, B; Omega) ∈ [0, 1]`. `C = 1` means the full domain was active.

**Definition 5.4 (Comparison result).**
Every `compare(A, B)` returns `(D, C)`. A result with `D = 0, C = 0.2`
is not equivalent to `D = 0, C = 1.0`.

**Theorem 5.5 (Symmetry).**
`Active(A, B) = Active(B, A)` by definition (mask comparison is symmetric),
so `D(A, B; Omega) = D(B, A; Omega)` and `C(A, B; Omega) = C(B, A; Omega)`. ∎

**Theorem 5.6 (Triangle inequality — fixed domain).**
When `Active(A, B) = Active(B, C) = Active(A, C) = Omega` (shared full domain),
`D(A, C; Omega) ≤ D(A, B; Omega) + D(B, C; Omega)`. Proved in
`phase_V_metric_proof.md §7` and `phase_V_missing_data_counterexamples.md §5`. ∎

**Non-theorem.**
The triangle inequality does **not** hold in general when active domains
differ. See counterexample in `phase_V_missing_data_counterexamples.md §2`.

---

## 6. Relationship between EvidenceLevel and distance uncertainty

A DERIVED or EMPIRICAL value may carry higher measurement uncertainty than a
VERIFIED value for the same feature. The current model does not propagate this
uncertainty into the distance — a DERIVED value at distance `d` is treated
identically to a VERIFIED value at distance `d`.

A future extension (not in v0.7 scope) could inflate the distance contribution
of DERIVED and EMPIRICAL values:

```
d_weighted(a, b) := d_base(a, b) × uncertainty_factor(level_a, level_b)
```

where `uncertainty_factor(VERIFIED, VERIFIED) = 1.0` and
`uncertainty_factor(DERIVED, EMPIRICAL) > 1.0`.

This is recorded here as a known gap, not a planned deliverable.

---

## 7. Summary of invariants

| # | Invariant | Consequence if violated |
|---|-----------|------------------------|
| I-1 | UNKNOWN ≠ known-empty | Known-empty implementations incorrectly scored as unknown |
| I-2 | NOT_APPLICABLE ≠ UNKNOWN | Specification-only records incorrectly compared |
| I-3 | CONFLICTING excluded from comparisons | Arbitrary side-taking inflates confidence |
| I-4 | Active(A, B) = ∅ → dist = None, not 0 | Zero asserts total dissimilarity; None asserts absence of evidence |
| I-5 | Encoding is deterministic given the same OrderedVocabulary | Comparison results are not reproducible |

These invariants are testable. `geolang/invariants.py` (Phase V) must include
a property-based test for each one.
