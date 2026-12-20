# GEO-LANG — Construct Validity and the Language-vs-Architecture Distinction

**Status:** Research finding — v0.7.9 pilot evaluation  
**Created:** v0.7.9  
**Related:**
- `scripts/expert_validation.py` — pilot judgment comparison
- `output/pca_validation/pca_validation_results.md` — PCA distortion analysis
- `phases/VII/README.md` — Phase VII validation plan
- `ROADMAP.md` — v2.0 research trajectory

---

## 1. The core finding

The pilot evaluation (15 pairs, 10 implementations) produced a Spearman
correlation of **ρ = 0.7188** between GEO-LANG computed distances and
expert-assigned distances derived from published language-paradigm taxonomies
(van Roy & Haridi 2004; Nanz & Furia 2015).

Moderate agreement.  But the five largest *disagreements* are arguably more
informative than the correlation itself.

| Pair | Expert distance | GEO-LANG distance | Δ |
|------|----------------|-------------------|---|
| gcc / rustc | 0.250 | 0.557 | +0.307 |
| ghc / ocaml | 0.450 | 0.756 | +0.306 |
| luajit / hotspot | 0.500 | 0.793 | +0.293 |
| coq / swi_prolog | 0.750 | 0.924 | +0.174 |
| cpython / hotspot | 0.650 | 0.820 | +0.170 |

In every case GEO-LANG scores the pair as *more different* than the expert
taxonomy does.  The pattern is consistent and directional.

---

## 2. The construct-validity question

A systematic pattern of disagreement is not automatically a defect.  It
raises a sharper question:

> **Are GEO-LANG and the expert taxonomy measuring the same thing?**

The expert taxonomy is built on *surface-level language-family resemblance*:
functional vs imperative, static vs dynamic, concurrent vs sequential.  It
groups `gcc` and `rustc` together because both compile systems-level
imperative programs.

GEO-LANG is built on *implementation-architecture features*: compilation
pipeline topology, memory model primitives, concurrency graph structure,
execution mechanism category.  It separates `gcc` from `rustc` because their
memory models (manual vs ownership-enforced), type-system machinery (C
generics vs monomorphisation), and concurrency primitives differ structurally.

These are *two different constructs*.

| Construct | What it measures | Reference |
|-----------|-----------------|-----------|
| **Language-family similarity** | Paradigm, type discipline, intended use domain | van Roy & Haridi 2004 |
| **Implementation-architecture similarity** | Compilation pipeline, memory model, execution mechanism, concurrency topology | GEO-LANG (this framework) |

The five disagreement pairs all sit at the boundary: they share the *same
paradigm family* but differ substantially in *implementation architecture*.

- **gcc / rustc**: Both AOT-compile to native code; paradigm taxonomy groups
  them.  But rustc's ownership type system, borrow checker, monomorphisation
  pipeline, and zero-cost abstraction model produce a different architectural
  fingerprint from gcc's C/C++ multi-language compilation architecture.

- **ghc / ocaml**: Both are functional language compilers with native-code
  backends.  But GHC's lazy evaluation model, STG intermediate representation,
  parallel GC, and continuation-passing compilation topology produce
  an architectural profile that GEO-LANG separates sharply from OCaml's
  strict-evaluation, multicore-aware runtime.

- **luajit / hotspot**: Both JIT-compile.  But LuaJIT uses trace JIT over a
  register-based VM with no managed heap type hierarchy; HotSpot uses tiered
  method JIT over a managed heap with a full class hierarchy and safepoint GC.
  Paradigm taxonomy notes the shared "JIT" label; GEO-LANG encodes the
  difference in memory model, type architecture, and concurrency primitives.

---

## 3. Why this distinction matters for the framework's contribution

If GEO-LANG is measuring implementation-architecture similarity rather than
language-family similarity, then:

1. **Agreement with paradigm taxonomies is not the right validation target.**
   Partial agreement (ρ ≈ 0.72) is expected and appropriate — the two measures
   share some signal (paradigm shapes implementation choices) but are not
   interchangeable.

2. **The disagreements are not errors to correct.** They are the cases where
   GEO-LANG is saying something the expert taxonomy cannot: "these two
   implementations sit in the same language family but are architecturally
   distant."  That is a potentially novel and useful claim.

3. **The right validation target is construct validity, not convergent
   validity with paradigm taxonomies.**  Specifically:
   - Does GEO-LANG's distance correlate with *implementation-level* expert
     judgments (e.g. from compiler-architecture specialists rating pipeline
     similarity)?
   - Does it predict outcomes that implementation architecture predicts
     (e.g. FFI friction, porting effort, interoperability cost)?
   - Is it stable across minor corpus changes (version stability)?

---

## 4. Recommended framing for publication

The following formulation is defensible given the current evidence:

> *GEO-LANG produces structured architectural similarity relationships that
> exhibit substantial agreement with language-paradigm expert assessments
> (ρ = 0.72) and demonstrate relative ranking stability under moderate
> feature-weight variation.  Systematic disagreements between GEO-LANG
> distances and paradigm-taxonomy distances suggest that GEO-LANG captures
> implementation-level architectural distinctions that are not fully
> represented by conventional language-family classifications.  This
> positions GEO-LANG as a potential complement to, rather than replacement
> for, existing paradigm taxonomies — measuring a distinct construct
> (implementation architecture) that shares partial signal with but is
> not reducible to language-family similarity.*

---

## 5. What must NOT be claimed without further validation

- That ρ = 0.72 is evidence of GEO-LANG's accuracy.  It is evidence of
  *partial convergence* with a different construct.
- That the disagreement pairs reflect GEO-LANG errors.  They may reflect
  genuine architectural distinctions that the paradigm taxonomy does not
  encode.
- That the 15-pair pilot set is a sufficient validation sample.  With only
  15 pairs sharing 10 implementations (non-independent), the ρ value has
  wide confidence intervals and must be treated as preliminary.
- That GEO-LANG is "validated."  The pilot evaluation is an internal
  consistency check and a research finding.  Independent validation requires
  the Phase VII protocol.

---

## 6. The construct-validity test agenda

The following tests would distinguish the two interpretations:

### Test A — Implementation-specialist judgments (Phase VII prerequisite)
Collect pairwise similarity judgments from at least 3 independent assessors
who are *compiler and runtime engineers* (not programming-language theorists).
Ask them to rate architectural similarity, not paradigm similarity.
Predicted outcome: GEO-LANG distances should correlate more strongly with
these judgments than with paradigm-taxonomy distances.

### Test B — Downstream prediction (Phase VII optional)
Identify a downstream task that implementation architecture predicts —
e.g. estimated effort to write a binding between two runtimes (FFI
complexity), or the number of adaptation steps needed to port a codebase.
Test whether GEO-LANG distances predict these outcomes better than paradigm
distances.

### Test C — Disagreement-pair architectural audit
For each of the five high-disagreement pairs, write a structured analysis of
*which specific GEO-LANG dimensions* drive the high distance:
- Which features are encoded differently?
- Do those feature differences correspond to real, documented implementation
  differences in the literature?
- If yes: GEO-LANG is correctly capturing an architectural distinction the
  expert taxonomy ignores.
- If no: the high distance reflects an encoding error or a misaligned term
  in the taxonomy.

This audit is the minimum necessary step before claiming the disagreements
are a contribution rather than a bug.  It can be done immediately using the
existing `scripts/expert_validation.py --save-judgments` and the per-pair
dimension breakdown in `compare.py`.

---

## 7. Summary of implications for each research phase

| Phase | Implication |
|-------|-------------|
| **Phase VII (Validation)** | Primary validation target must be implementation-specialist judgments, not paradigm taxonomy. Add Test A and Test C to the Phase VII plan. |
| **Phase VIII (Publication)** | The construct distinction should be part of the paper's contribution framing, not a caveat. The five disagreement pairs are a finding to investigate, not a limitation to minimise. |
| **ROADMAP.md v2.0** | The research question "does GEO-LANG measure language similarity or implementation-architecture similarity?" should be an explicit, numbered research question for v2.0. |
| **v1.0 terminal release** | The ρ = 0.72 result should be reported as "partial convergence with paradigm taxonomy, consistent with measuring a distinct construct" — not as "72% accurate." |

---

## 8. References

- van Roy, P. & Haridi, S. (2004). *Concepts, Techniques, and Models of
  Computer Programming*. MIT Press. Table 2.1 (paradigm classification).
- Nanz, S. & Furia, C.A. (2015). A comparative study of programming languages
  in Rosetta Code. *ICSE 2015*.
- Aho, A.V., Lam, M.S., Sethi, R. & Ullman, J.D. (2006). *Compilers:
  Principles, Techniques, and Tools*, 2nd ed. (Compiler architecture taxonomy.)
- Kosub, S. (2019). A note on the triangle inequality for the Jaccard distance.
  *Pattern Recognition Letters*, 120, 36–38.

---

*Document status: preliminary research finding — pilot evaluation v0.7.9.*  
*This is an open research question, not a closed conclusion.*  
*Maintained in: `specs/construct_validity.md` (this file).*
