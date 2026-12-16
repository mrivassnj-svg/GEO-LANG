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

GEO-LANG therefore distinguishes **five distinct data states** for every
feature value. These states are not interchangeable. Conflating them produces
measurement errors that propagate silently through downstream comparisons.

---

## 2. The five data states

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

These rules apply to `encode_record` in `embed.py` (Phase IV implementation):

| State | Encoding | Rationale |
|-------|----------|-----------|
| Comparable (VERIFIED, DERIVED, EMPIRICAL) | Appropriate per-dimension encoding (§ component spaces) | Standard |
| INFERRED (default excluded) | NaN sub-vector | Treat as UNKNOWN by default |
| INFERRED (include_inferred=True) | Appropriate per-dimension encoding | Caller accepts epistemic risk |
| UNKNOWN | NaN sub-vector | No information; must not pollute distance |
| NOT_APPLICABLE | Dedicated sentinel sub-vector distinct from NaN | Different semantics from UNKNOWN |
| CONFLICTING | NaN sub-vector | No resolved value to encode |
| Known empty (VERIFIED ∅) | Zero sub-vector | Substantive claim: nothing present |

**Critical rule:** NaN ≠ zero in the encoding.  
Any distance function that treats NaN as zero conflates "no evidence" with
"nothing present" — the fundamental error this model is designed to prevent.

**NOT_APPLICABLE vs UNKNOWN in encoding:**  
Both are non-comparable, but they have different downstream meanings.
Using a distinct sentinel (e.g. a sub-vector of −1 or a separate boolean mask)
preserves the distinction for future analyses. The exact representation is a
Phase IV implementation decision; this document requires only that the two
states produce different encodings.

---

## 5. Distance over partial evidence

**Definition 5.1 (NaN-masked distance).**  
Let `φ(I)` be the encoding of implementation `I`. Define the *active
sub-space* for a pair (A, B) as:

```
Active(A, B) := { d : encoding of d in φ(A) is non-NaN
                        ∧ encoding of d in φ(B) is non-NaN }
```

The GEO-LANG distance is defined only over `Active(A, B)`:

```
dist(A, B) := d_hybrid( φ(A)|_Active , φ(B)|_Active )
```

where `|_Active` denotes restriction to the active sub-space.

**Definition 5.2 (Incomparable pair).**  
If `Active(A, B) = ∅` then `dist(A, B) := None`.  
`None` is not `0`. Zero would assert total dissimilarity; `None` asserts
insufficient evidence to measure similarity at all.

**Theorem 5.3 (NaN-masking preserves symmetry).**  
`Active(A, B) = Active(B, A)` by definition, so `dist(A, B) = dist(B, A)`
whenever the underlying component distances are symmetric.  ∎

**Open question (Phase V):**  
Does NaN-masking preserve the triangle inequality? Specifically: if
`Active(A, C) ⊂ Active(A, B) ∩ Active(B, C)`, can the standard proof be
adapted? This requires careful analysis when A and C share fewer known
dimensions than A–B or B–C.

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
