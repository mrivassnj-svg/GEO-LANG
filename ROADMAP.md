# GEO-LANG Research Roadmap

This document records the announced research trajectory for GEO-LANG.
It is a living document — versions may be revised as research outcomes
become clearer.  Each version must earn its place through measurable
improvement and interpretability, not through accumulated features.

---

## v1.0 — Foundational Framework  *(terminal research release)*

**Geometric dimension: 2-D**  
**Status: Declared complete at v0.7.9**

### Scope

v1.0 declares the current implementation as the definitive foundational
release of GEO-LANG.  It is the reference point against which all future
versions are compared.  No new feature dimensions, no corpus expansion,
no visualisation changes will be made under the v1.0 label.

### What was established

**Mathematical foundations**
- Hybrid product space `G = G_SET × G_CAT × G_REL × G_DGRAPH × G_GRAPH × G_SEM`
  with a weighted per-component distance over state-mask-evidenced dimensions.
- All component distance functions proved to be full metrics
  (`specs/phase_IV_component_spaces.md`).
- Aggregate hybrid distance proved to be a pseudo-metric over a fixed
  comparison domain (`specs/phase_V_metric_proof.md`).
- Triangle inequality counterexample for pair-normalised GED documented
  (§7.1) and resolved by Jaccard combined (Theorem 7.2, §7.2).
- Proof-defect in §7.2.3 acknowledged and corrected; M4 proof cites
  Kosub (2019) as the authoritative derivation.

**Feature representation**
- 8 architectural dimensions with closed canonical vocabularies.
- Evidence-state mask system (PRESENT / UNKNOWN / NOT_APPLICABLE / CONFLICTING).
- Mandatory `EvidenceLevel` on every stored feature value (VERIFIED through CONFLICTING).
- `GeometryStatus` per dimension (EXACT / APPROXIMATE) with rationale.

**2-D projection — published as exploratory visualisation only**
- PCA 2-D projection implemented (`scripts/plot_pca.py`, `scripts/validate_pca.py`).
- Quantitative validation results published in
  `output/pca_validation/pca_validation_results.md`:
  - Spearman ρ = 0.6096 (poor rank preservation)
  - Kruskal stress-1 = 0.4578 under the standardised scaling rule (0.5290 as
    originally published with max-normalisation; poor fit either way — far above 0.10 threshold)
  - Variance explained: 32.3 % (PC1 = 17.7 %, PC2 = 14.7 %)
- **The 2-D PCA plot is an exploratory overview only.**
  It must not be used to infer precise architectural distances.
  GHC is the most systematically misplaced implementation in 2-D.
- Distortion, limitations, and misplaced pairs are documented in full.

**Pilot corpus**
- 10 verified implementations: GCC, CPython, GHC, SWI-Prolog, LuaJIT,
  Coq, OCaml, rustc, Java HotSpot, Erlang/OTP.
- 45 pairwise distances computed and published.

**Reference implementation**
- 280 automated tests (INV-1 through INV-29).
- No third-party runtime dependencies (Python 3.10+).
- `scripts/sensitivity_analysis.py`, `scripts/run_experiments.py`,
  `scripts/validate_pca.py`, `scripts/expert_validation.py`.

### What v1.0 does NOT claim

- Independent expert validation has not been completed.
  `scripts/expert_validation.py` ships with a pilot judgment set
  assigned by the research lead.  It is an internal consistency check,
  not an independent validation result.
- The 2-D PCA visualisation is not a faithful map of the feature space.
- Synthetic sensitivity analysis on 30+ implementations has not been run.
- `hypothesis`-based property tests for the triangle inequality are not yet
  in place.

These are explicitly open items; they are recorded as prerequisites for
declaring the mathematical validation milestone (MILESTONE_v0.8.md) closed,
and as inputs to v2.0.

---

## v2.0 — Spatial Representation  *(future research)*

**Geometric dimension: 3-D**  
**Status: Preliminary feasibility study complete and frozen (v2.0-exploration); full v2.0 not started**

### Motivation

The v1.0 PCA results (stress-1 = 0.46; 0.53 under the original max-normalisation) confirm that 2-D is insufficient
to represent the GEO-LANG feature space without significant distortion.
v2.0 investigates whether 3-D reduces distortion to an acceptable level
(Kruskal stress-1 < 0.10 is a commonly cited threshold for a "good" fit).

### Research questions

1. Does 3-D PCA or MDS achieve stress-1 < 0.10 on the pilot corpus?
2. Are the architectural clusters identified in 2-D (compilation-focused,
   VM-based, logic/proof) stable in 3-D?
3. What does the third principal component represent architecturally?
   (Hypothesis: it captures the GC / ownership / manual memory axis.)
4. Is interactive 3-D visualisation interpretable by domain experts, or
   does the added dimension obscure rather than clarify relationships?

### Planned work

- **MDS and t-SNE / UMAP evaluation**: compare stress-1 across k = 2, 3, 4
  components to find the elbow in the stress curve.
- **3-D Shepard diagram**: repeat the Spearman ρ and stress-1 analysis
  from v1.0 at k = 3.
- **Cluster stability analysis**: compute silhouette scores for
  qualitative architectural clusters at k = 2 and k = 3.
- **Interactive visualisation**: Three.js or Plotly 3-D scatter, exported
  as a self-contained HTML artefact.
- **Corpus expansion prerequisite**: at least 20 implementations are
  needed for 3-D MDS to be statistically meaningful (minimum n for
  reliable stress estimation with 3 coordinates).
- **Independent expert validation**: the Phase VII protocol defined in
  `scripts/expert_validation.py` must be executed before any 3-D
  visualisation is claimed to reflect expert agreement.

### Entry criterion

v2.0 work begins only after:
1. MILESTONE_v0.8.md DoD items 2 (hypothesis tests), 5 (synthetic corpus),
   and 6 (expert validation plan) are closed.
2. The pilot corpus has been expanded to at least 20 implementations.
3. A 3-D stress-1 measurement shows measurable improvement over 2-D.

---

## v3.0 — Higher-Dimensional Geometry  *(long-term research)*

**Geometric dimension: 4-D and above**  
**Status: Speculative — requires v2.0 findings as prerequisites**

### Motivation

Some architectural relationships may require more than three dimensions to
represent without distortion.  Additionally, language implementations evolve
over time, and version-to-version changes introduce a natural temporal
dimension that is absent from a static geometric model.

### Research questions

1. What is the minimum number of dimensions k at which GEO-LANG stress-1
   falls below 0.05 (excellent) for a 50+ implementation corpus?
2. Can temporal evolution (e.g. GCC 4 → GCC 13) be modelled as a
   trajectory in k-dimensional space?
3. Are additional architectural dimensions (ABI stability, linking model,
   plugin architecture) worth adding, and do they improve stress or
   inter-rater agreement?
4. What mathematical methods allow meaningful interpretation of dimensions
   4 and above in terms of architectural concepts?

### Caution on dimension inflation

**More dimensions are not automatically better.**  Each added dimension
must earn its place through:

1. **Measurable stress reduction**: the marginal stress improvement from
   adding dimension k must exceed a minimum threshold (suggested: Δσ > 0.02).
2. **Interpretability**: at least one architectural property must be
   identifiable as the primary loading of the new dimension.
3. **Stability**: removing one implementation from the corpus should not
   change the axis interpretation substantially (leave-one-out test).

The standard MDS practice is to plot stress-1 against k and choose the
elbow — the smallest k at which the stress curve flattens.  GEO-LANG
will follow this practice rather than adding dimensions opportunistically.

### Entry criterion

v3.0 work begins only after:
1. v2.0 is complete and the 3-D stress results are published.
2. The stress-vs-k curve at k = 2, 3, 4 has been computed and the elbow
   identified.
3. Temporal corpus data (at least two dated versions of one implementation)
   is available with VERIFIED evidence.

---

## Summary

| Version | Dimension | Focus | Status |
|---------|-----------|-------|--------|
| v1.0 | 2-D | Foundational framework; mathematical proofs; exploratory 2-D PCA | **Terminal release** |
| v2.0 | 3-D | Spatial representation; cluster stability; independent validation | Feasibility study frozen; full study future |
| v3.0 | 4-D+ | Temporal trajectories; higher-dimensional geometry | Long-term research |

> *Each added dimension should earn its place through measurable improvement
> and interpretability.  MDS research commonly evaluates stress across
> dimensions to find a reasonable trade-off.*

---

*Document status: v0.7.9 — initial announcement.*  
*Maintained in: `ROADMAP.md` (this file).*

---

## Revision note — tree-first (post-v0.7.9 diagnostics)

Diagnostics in `GEO-LANG_v0_6/output/tree_analysis/results.md` show that the
pilot corpus is not distinguishable from noise as a low-dimensional map, but has
significant hierarchical structure (cophenetic r = 0.891, p = 0.003-0.024 against
random-metric nulls). Consequences for the plan above:

1. **v2.0 primary deliverable is a phylogeny-style tree** (Newick + dendrogram)
   with support values from corpus resampling; the 3-D view is secondary and must
   be shown with its stress, its free-parameter count, and the null baseline.
2. **Entry criterion 3 for v2.0 changes** from "3-D stress shows improvement over
   2-D" to "3-D stress is below the random-metric null by a margin larger than
   null variation". Improvement alone is expected from added parameters.
3. **Corpus expansion should add close relatives** (clang, PyPy, GraalVM, Scala,
   a second Lisp or ML) so derivative/scaffold relationships appear as short
   branches. Test: derivatives attach near their scaffold.
4. **Research question added:** does the relationship graph R
   (`version_of`, `dialect_of`, `inspired_by`) agree with the distance-derived
   tree? R is currently not used for scoring (phase_IV_hybrid_geometry.md).
5. **Leave-one-out axis test** (GHC / PC3) moves from v3.0 to v2.0.

### Status reconciliation (supersedes conflicting wording elsewhere)

| Item | Status | Meaning |
|------|--------|---------|
| v1.0 (v0.7.9) | **Frozen** | Mathematical definitions, implementation, 2-D exploratory analysis, documented limitations. Numerical errata only (stress scaling); no new visualisation work under this label. |
| v0.8 milestone (`MILESTONE_v0.8.md`) | **Open** | Validation items (hypothesis-based triangle tests, 30-implementation synthetic sensitivity run, expert-validation execution) remain open and are tracked there. v1.0 being frozen does not close them. |
| Dimensionality investigation | **Frozen as preliminary v2.0 feasibility study** | `output/dimensionality_investigation.md` + `output/tree_analysis/`. Reopen only when the criteria below are met. |
| v2.0 (full) | **Not started** | Requires: corpus >= 20 including derivative clusters (clang, PyPy, GraalVM, Scala); 3-D stress below the random-metric null by more than null variation; GHC/PC3 leave-one-out test; independent expert validation. |
| v3.0 | **Deferred** | Only if v2.0 results justify 4-D+ or temporal modelling. |

No new feature dimensions, mathematical operators, or framework redesign are
authorised under this reconciliation.

### Stress scoring rule (standardised)

All stress values are Kruskal stress-1 computed after rescaling projected
distances by the least-squares scalar fit to the GEO-LANG distances (identical
for PCA, classical MDS, and SMACOF). Earlier figures used max-normalisation for
PCA/cMDS and SMACOF's internal value, which overstated PCA/cMDS stress
(PCA k=2: 0.529 -> 0.458). Spearman rho is unaffected.
