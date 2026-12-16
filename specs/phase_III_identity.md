# GEO-LANG — Implementation Identity Specification

**Document status:** Draft v0.1  
**Phase:** III (Implementation Identity Specification)  
**Implements:** `GEO-LANG_v0_6/geolang/model.py` — `FeatureRecord`

---

## 1. The core question

What makes two implementation records *the same*? Three distinct relations
are needed, not one:

| Relation | Meaning | Example |
|----------|---------|---------|
| **Identical** | Same record — same identity, same values, same evidence | GCC 13.2.0 compared with itself |
| **Equivalent** | Different records, same feature profile after normalisation | GCC 13.2.0 and GCC 13.2.1 if no dimension changed |
| **Architecturally distinct** | Differ on at least one comparable dimension above a threshold | GCC vs CPython |

Without this three-way distinction, the similarity score has no calibration:
we cannot say "this score is high" without knowing what score identical or
equivalent implementations produce.

---

## 2. Implementation identity record

**Definition 2.1 (Implementation identity record).**  
An implementation identity record `I` is a tuple:

```
I = (impl_id, name, version, build_target, research_focus)
```

where:
- `impl_id` is a unique lowercase underscore-separated string (the primary key)
- `name` is a human-readable display name
- `version` is a version string in the form understood by the project
- `build_target` is the platform/ABI target (e.g. `x86_64-linux-gnu`)
- `research_focus` is a one-line description of why this implementation is in the corpus

**Definition 2.2 (Feature record).**  
A feature record `F(I)` is a mapping:

```
F(I) : DimensionID → Annotated
```

where `DimensionID ∈ {F-PARADIGM, F-EXECUTION, F-TYPING, F-MEMORY,
F-CONCURRENCY, F-INTEROP, F-COMPILATION, F-CONTROL}` and `Annotated`
is defined in `evidence.py`.

A missing key is treated as `(⊥, UNKNOWN)` per §2 of `phase_I_missing_data.md`.

---

## 3. Identity relation (Def-ID)

**Definition 3.1 (Identical records).**  
Two feature records `F(A)` and `F(B)` are *identical* iff:

```
A.impl_id = B.impl_id
∧ ∀ d ∈ DimensionID : F(A)(d).value = F(B)(d).value
                      ∧ F(A)(d).level = F(B)(d).level
```

**Revised** (see `phase_V_missing_data_counterexamples.md §10`):

Identical records satisfy `D(A, B; Omega) = 0` when `Active(A, B) ≠ ∅`,
since every per-dimension distance is 0 for equal values.

When all dimensions are UNKNOWN (or NOT_APPLICABLE), `Active(A, B) = ∅`
and `D(A, B; Omega) = None` — not 0. This is correct: we cannot measure
distance between two records when neither has any comparable evidence,
even if they are syntactically identical.

**Rule:** Identity is determined by syntactic equality of values and evidence
levels, not by distance. Distance is undefined (None) when there is nothing
to compare.

**Note:** identity requires equal evidence levels, not just equal values.
A VERIFIED frozenset `{"functional"}` and a DERIVED frozenset `{"functional"}`
have the same value but different epistemic status — they are not identical
records. This is intentional: upgrading evidence is a meaningful change.

---

## 4. Equivalence relation (Def-EQ)

**Definition 4.1 (Value-equivalent records).**
**Revised** (see `phase_V_missing_data_counterexamples.md §11`):
Two feature records `F(A)` and `F(B)` are *value-equivalent* iff:

```
Active(A, B) ≠ ∅
∧ ∀ d ∈ Active(A, B) : F(A)(d).value = F(B)(d).value
```

The non-empty active set requirement prevents vacuous equivalence: two records
with no comparable dimensions are **incomparable**, not equivalent. Completely
UNKNOWN records cannot be called value-equivalent regardless of their
syntactic structure.

**Corollary 4.2.**
Value-equivalent records satisfy `D(A, B; Omega) = 0` over `Active(A, B)`.
Coverage `C` reflects what fraction of the declared domain was active.

**Definition 4.3 (Corpus equivalence).**  
Two distinct `impl_id` values should not appear in the same corpus as
value-equivalent records unless they represent intentionally distinct
research entries (e.g. two build targets of the same project).

The corpus validator (Phase VI) should warn on value-equivalent pairs.

---

## 5. Architectural distinction

**Definition 5.1 (Architecturally distinct implementations).**  
Two implementations A and B are *architecturally distinct* iff there exists
at least one dimension `d` in their comparison domain such that:

```
d_i(φ_i(A), φ_i(B)) > δ
```

where `δ` is a dimension-specific threshold (to be calibrated in Phase VII).

For the initial corpus, `δ = 0` is used: any non-zero per-dimension distance
counts as architectural distinction on that dimension.

**Note on F-EXECUTION:**  
Because F-EXECUTION is Categorical, its distance is 0 or 1 exactly.
GCC and GHC both have `F-EXECUTION = ahead_of_time_compiler`, so
`d_CAT(GCC, GHC) = 0` — they are *not* architecturally distinct on that
dimension. This is a correct observation: both are AOT compilers. The
overall architectural distinction comes from the other 7 dimensions.

---

## 6. Version identity

A version change to an implementation may or may not change its feature
profile.

**Definition 6.1 (Version-stable change).**  
A version bump `I_v1 → I_v2` is *version-stable on dimension `d`* iff:

```
F(I_v1)(d).value = F(I_v2)(d).value
```

**Definition 6.2 (Architectural change).**  
A version bump is an *architectural change on dimension `d`* iff:

```
F(I_v1)(d).value ≠ F(I_v2)(d).value
∧ comparable(F(I_v1)(d))
∧ comparable(F(I_v2)(d))
```

Example: CPython 3.11 introduced the specialising adaptive interpreter.
This changes `F-COMPILATION` (new pipeline stages) and potentially
`F-EXECUTION`. The two version records are architecturally distinct on
those dimensions.

GEO-LANG tracks version-specific records as separate `impl_id` entries
(e.g. `cpython_311`, `cpython_312`) when an architectural change is
documented. Minor version bumps with no architectural change share an
`impl_id` by convention.

---

## 7. Relationship to the geometric embedding

The identity relation defines the *diagonal* of the product space G:

```
Δ_G = { (φ(A), φ(B)) : A and B are identical }
```

For the product-space distance to satisfy the identity axiom of a metric
(`d(x, y) = 0 ⟺ x = y`), we need:

```
dist(A, B) = 0 ⟺ A and B are value-equivalent
```

This is weaker than strict identity (it ignores `impl_id` and evidence levels)
but stronger than the trivial pseudo-metric (which may have `dist = 0` for
distinct points).

**Whether GEO-LANG achieves a full metric or only a pseudo-metric** depends
on whether the per-component distances separate points, i.e. whether two
value-equivalent but non-identical records always have `dist = 0`.
By Definition 4.1 and the properties of Jaccard distance, this holds for
set-valued dimensions. It also holds for the categorical distance.

The claim `dist(A, B) = 0 ⟹ A and B are value-equivalent` is therefore
provable from the component distance definitions — this is handled in
`specs/phase_V_metric_proof.md`.

---

## 8. Impl_id uniqueness constraint

**Rule 8.1.**  
Each `impl_id` must be unique within a corpus. The corpus loader must reject
duplicate `impl_id` values with a hard error (not a warning).

**Rule 8.2.**  
An `impl_id` must remain stable across corpus versions for the same
implementation at the same version and build target. Changing an `impl_id`
is equivalent to removing the old entry and adding a new one — it severs
all historical comparisons.

**Rule 8.3.**  
When an implementation changes architecturally between versions, a new
`impl_id` is created (e.g. `cpython` → `cpython_311`) rather than mutating
the existing record. The old record is preserved.

---

## 9. Summary table

| Concept | Formal definition | Impl reference |
|---------|-----------------|----------------|
| Identity record | `(impl_id, name, version, build_target, research_focus)` | `FeatureRecord.impl_id` etc. |
| Feature record | `DimensionID → Annotated` | `FeatureRecord.features` |
| Identical | Same `impl_id` + all values and levels equal | `dist = 0` guaranteed |
| Value-equivalent | Comparable values agree on all shared dimensions | `dist = 0` over shared domain |
| Architecturally distinct | `d_i > δ` on at least one dimension | `dist > 0` |
| Version-stable change | No dimension value changes | Same feature record |
| Architectural change | At least one comparable dimension value changes | New `impl_id` recommended |
