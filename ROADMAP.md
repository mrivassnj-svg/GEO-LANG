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
  - Kruskal stress-1 = 0.5290 (poor fit — far above 0.10 threshold)
  - Variance explained: 32.3 % (PC1 = 17.7 %, PC2 = 14.7 %)
- **The 2-D PCA plot is an exploratory overview only.**
  It must not be used to infer precise architectural distances.
  GHC is the most systematically misplaced implementation in 2-D.
- Distortion, limitations, and misplaced pairs are documented in full.

**Pilot empirical findings**
- Expert comparison (15 pairs, pilot set): Spearman ρ = 0.7188 against
  paradigm-taxonomy distances.  Substantial positive association.
- Sensitivity (OAT, 8 dimensions × 7 weights): all 8 dimensions show HIGH
  influence (max MAD > 0.05).  Rankings stable under moderate weight changes
  (ρ ≥ 0.98 at ×2 weight), shifting materially only at ×10.
- **Construct-validity finding**: systematic over-separation on gcc/rustc,
  ghc/ocaml, luajit/hotspot — pairs sharing paradigm family but differing
  in implementation architecture.  GEO-LANG may be measuring a distinct
  construct from language-family similarity.
  See `specs/construct_validity.md` for analysis.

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

## v0.9 — Classification Framework Stabilisation  *(current active work)*

**Status: Active (this release)**

### What was completed in v0.9

- Corpus expanded from 10 → 20 VERIFIED implementations (190 pairwise distances).
  Five new additions: GraalVM Native Image, Wasmtime, MicroPython, Racket, Janet.
- Hierarchical cluster module (`geolang/cluster.py`) with four correctness fixes:
  1. `IncompleteDistanceMatrix` replaces silent zero-fill for missing pairs.
  2. Cluster centroids skip UNKNOWN/NOT_APPLICABLE dimensions; graph edges preserved.
  3. NEW cluster events set `is_stable = False` in `StabilityReport`.
  4. `ClusterAssignment.mean_distance_to_members` replaces misleading `distance_to_centroid`.
- 23 new cluster-correctness tests (`tests/test_cluster.py`) wired into CI.
- Total: **307 automated tests** across 4 Python versions.
- README, ROADMAP, PHASES.md reconciled with implementation state.

### Open items before v2.0 can begin

1. Fresh dimensionality stress-curve analysis on the 20-impl corpus
   (prior results were computed on n=10; must not be carried forward).
2. Independent expert validation execution (recruit ≥3 assessors per
   `specs/phase_VII_expert_validation.md`).
3. Version-stability corpus entries (gcc_10, gcc_13).

---

## v2.0 — Spatial Representation  *(future research)*

**Geometric dimension: 3-D**
**Status: Planned — entry criteria not yet met (see above)**

### Motivation

The v1.0 PCA results (stress-1 = 0.53) confirm that 2-D is insufficient
to represent the GEO-LANG feature space without significant distortion.
v2.0 investigates whether 3-D reduces distortion to an acceptable level
(Kruskal stress-1 < 0.10 is a commonly cited threshold for a "good" fit).
The dimensionality analysis must be recomputed on the 20-impl corpus before
any claim about optimal k can be made.

### Research questions

1. Does 3-D PCA or MDS achieve stress-1 < 0.10 on the 20-implementation corpus?
2. Are the five architectural clusters (AOT, Bytecode/VM, Purely Functional,
   Logic/WAM, Wasmtime singleton) stable in 3-D?
3. What does the third principal component represent architecturally?
4. **Does GEO-LANG measure language-family similarity or implementation-
   architecture similarity?**  The v1.0 pilot evaluation (ρ = 0.72) shows
   systematic over-separation for gcc/rustc, ghc/ocaml, luajit/hotspot.
   v2.0 must test whether GEO-LANG distances correlate more strongly with
   *implementation-specialist* judgments than with paradigm taxonomies.
   See `specs/construct_validity.md` for the test agenda.

### Planned work

- Recompute stress-vs-k curve (k = 2..7) on the full 20-impl corpus.
- 3-D Shepard diagram: repeat Spearman ρ and stress-1 at k = 3.
- Cluster stability: silhouette scores at the new corpus size.
- Interactive 3-D visualisation (Plotly / Three.js, self-contained HTML).
- Independent expert validation: execute `specs/phase_VII_expert_validation.md`.
- Corpus expansion to 25+ (Lean/Agda for proof-cluster split test;
  gcc_10/gcc_13 for version-stability entries).

### Entry criterion

v2.0 work begins only after:
1. Fresh dimensionality analysis on 20-impl corpus is complete and published.
2. Independent expert validation is executed (not just planned).
3. A 3-D stress-1 measurement shows improvement over 2-D.
4. `specs/construct_validity.md` §6 Test C is complete.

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
| **v0.9** | 2-D | Corpus 20 impls; cluster correctness fixes; 307 tests | **Current** |
| v2.0 | 3-D | Spatial representation; cluster stability; independent validation | Planned |
| v3.0 | 4-D+ | Temporal trajectories; higher-dimensional geometry | Long-term |

> *Each added dimension should earn its place through measurable improvement
> and interpretability.  MDS research commonly evaluates stress across
> dimensions to find a reasonable trade-off.*

---

*Document status: v0.9 — updated to reflect corpus expansion and cluster correctness work.*
*Maintained in: `ROADMAP.md` (this file).*
