# GEO-LANG — 3-D Dimensionality Investigation Results

> **Scope: n = 10 snapshot.** Reproduce with `--corpus data/pilot_corpus_n10.json` (the default
> `data/pilot_corpus.json` now holds 20 implementations). The n = 20 follow-up is in
> `output/tree_analysis_n20/results.md` and the ROADMAP "n = 20 update".
>
> **Status: FROZEN — preliminary v2.0 feasibility study.** Reopen only under the criteria in ROADMAP.md "Status reconciliation".
>
> **Revision notice (post-v0.7.9 review):** the stress values below have no null baseline, and the §5 non-Euclidean claim does not reproduce on the current code. See *Errata and revision* at the end of this document and `output/tree_analysis/results.md`.


**Generated:** v2.0-exploration  
**Script:** inline analysis (see below for reproducible commands)  
**Question:** Is 3-D a viable avenue for GEO-LANG v2.0?

---

## Executive summary

**Short answer: 3-D is a real improvement over 2-D, but it is not sufficient.
The stress curve has no clean elbow until k = 7.  Meaningful representation
of the GEO-LANG pilot corpus requires 7 dimensions for "good" stress — which
is not visualisable.  3-D is worth pursuing for spatial exploration, but must
be presented as a reduced, lossy view rather than a faithful representation.**

---

## Stress curve across methods

Table values use the standardised scoring rule (Errata E0). Three methods were compared: PCA (linear, maximises variance), classical MDS
(double-centering of distance matrix), and SMACOF (metric MDS, directly
minimises Kruskal stress-1).

| k | PCA stress-1 | PCA ρ | Classical MDS stress-1 | SMACOF stress-1 | SMACOF ρ |
|---|-------------|-------|------------------------|-----------------|----------|
| 1 | 0.576 | 0.636 | 0.481 | 0.451 | 0.645 |
| 2 | 0.458 | 0.610 | 0.372 | 0.262 | 0.747 |
| **3** | **0.326** | **0.734** | **0.271** | **0.173** | **0.756** |
| 4 | 0.288 | 0.765 | 0.195 | 0.112 | 0.854 |
| 5 | 0.245 | 0.715 | 0.124 | 0.075 | 0.917 |
| 6 | 0.209 | 0.708 | 0.099 | 0.052 | 0.945 |
| 7 | 0.163 | 0.721 | 0.069 | 0.037 | 0.967 |

Stress quality thresholds (Kruskal 1964):
- σ < 0.05: excellent  
- σ < 0.10: good  
- σ < 0.20: fair  
- σ ≥ 0.20: poor / very poor

---

## Findings

### 1. No clean elbow — no "right" k for this corpus

The stress curve decreases steadily from k=1 to k=7 without a sharp elbow.
This is a diagnostic: the GEO-LANG feature space is **genuinely high-dimensional**
for this corpus.  The 10 implementations were selected to maximise architectural
diversity (AOT compilers, VMs, proof assistants, actor runtimes), which is good
for research coverage but bad for low-dimensional projection.

There is no k ≤ 6 at which SMACOF achieves "good" stress (< 0.10).  SMACOF
reaches "good" only at k = 7 (σ = 0.037, ρ = 0.967).

### 2. 3-D is a meaningful improvement — but still poor

SMACOF at k = 3: σ = 0.173 (fair).  Compared to k = 2: σ = 0.262.
The stress improvement Δσ = 0.089 — well above the Δ > 0.02 criterion.
Spearman ρ improves from 0.747 to 0.756.

**3-D is a real gain, but "fair" stress means roughly 17% residual distortion.
Pairs that appear close in 3-D may still be architecturally distant.**

### 3. What the third dimension represents

PC3 (13.4% variance) has its strongest loadings on:
- `F-CONTROL:lazy_evaluation` (+0.151) and `F-CONTROL:imprecise_exceptions` (+0.151)
- `F-CONTROL:exceptions` (−0.151)
- `F-COMPILATION:renamer` (+0.151)

Implementation positions on PC3 (most negative → most positive):
- **CPython** (−7.46), LuaJIT (−4.91) — dynamic, eager, exception-heavy
- GCC (−1.40), Rustc (−2.77) — eager, structured error handling
- OCaml (+1.90), SWI-Prolog (+4.47) — mixed
- **GHC** (+13.14) — dominant outlier: lazy evaluation, STG renaming pass, imprecise exceptions

**PC3 is interpretable: it is the lazy-evaluation / functional-compilation axis.**
GHC sits so far from the other implementations on this axis that it creates most
of the distortion in k=2 — explaining why GHC was the most misplaced
implementation in the 2-D Shepard analysis.

### 4. What PC4 represents

PC4 (12.7% variance) loads on:
- `F-CONCURRENCY:os_threads` (+0.124)
- `F-MEMORY:private_heap` (−0.122) — process-isolated memory model
- `F-TYPING:duck_typing` (−0.120)
- `F-EXECUTION:ahead_of_time_compiler` (+0.119)

This is the **threading / memory isolation axis**: AOT+threaded (GCC, Rustc) vs
process-isolated (Erlang/OTP) vs dynamic duck-typed (CPython, LuaJIT).

### 5. The non-Euclidean problem

Classical MDS assumes the distance matrix can be embedded in Euclidean space.
GEO-LANG distances are not guaranteed to be Euclidean — the negative eigenvalues
in the double-centred matrix confirm this.  This means:

- PCA and classical MDS are approximating a non-Euclidean space with a Euclidean
  one; the residual stress is partly structural, not reducible by adding dimensions.
- SMACOF handles this better (it minimises stress directly without the Euclidean
  assumption), which is why SMACOF gives lower stress at every k.

---

## Verdict on 3-D as a research avenue

| Question | Answer |
|----------|--------|
| Does 3-D reduce stress significantly from 2-D? | **Yes** — Δσ = 0.09 (SMACOF), well above threshold |
| Is 3-D stress acceptable (< 0.10)? | **No** — σ = 0.17 (fair, not good) |
| Is PC3 architecturally interpretable? | **Yes** — lazy evaluation / functional compilation axis |
| Does 3-D fix GHC misplacement? | **Partially** — GHC is correctly separated on PC3, but still distorted in relation to other pairs |
| Is k=3 the elbow? | **No** — the curve continues to improve through k=7 |
| Does corpus size limit the finding? | **Yes** — with 10 maximally diverse implementations, any k will have high stress |

### Recommendation

**3-D is worth pursuing in GEO-LANG v2.0 as a spatial exploration tool,
with the following conditions:**

1. **Present it honestly.** Stress-1 = 0.17 must be reported alongside any
   3-D visualisation.  "Fair" stress means the visualisation is suggestive,
   not authoritative.

2. **Use SMACOF, not PCA.** SMACOF at k=3 gives σ = 0.173 vs PCA's σ = 0.326.
   For visualisation, SMACOF is the right algorithm.

3. **Corpus expansion is prerequisite.** The stress curve without an elbow is
   partly a consequence of 10 maximally diverse implementations.  With 20–30
   implementations including more intermediate cases (e.g. Scala, Haskell/GHCJS,
   V8, SpiderMonkey), the natural dimensionality may be lower.

4. **PC3 is the lazy-evaluation axis.** This is a genuine architectural
   dimension worth representing.  GHC's outlier position in k=2 is explained —
   and this counts as an architectural insight from the investigation.

5. **Target k=5 or k=6 as the "honest" embedding for quantitative work.**
   SMACOF at k=5 gives σ = 0.075 (good) and ρ = 0.917.  This is not
   visualisable but is the right space for distance-based analysis.

---

## What "good" k looks like — practical guidance

| Use case | Recommended k | Method | Stress | Notes |
|----------|--------------|--------|--------|-------|
| Interactive 3-D visualisation | 3 | SMACOF | 0.17 | Label as "fair approximation" |
| Cluster analysis / nearest neighbours | 5 | SMACOF | 0.075 | Good rank preservation (ρ=0.92) |
| Quantitative distance comparisons | Use GEO-LANG distances directly | — | — | No projection needed |
| Architecture paper figures | 3 with stress annotation | SMACOF | 0.17 | Mandatory: show Shepard diagram |

---

## Reproducible commands

```bash
cd GEO-LANG_v0_6
# PCA stress curve
python scripts/validate_pca.py --output-dir output/pca_validation --no-show

# Full dimensionality investigation (all k, all methods)
# See: scripts/dimensionality_analysis.py (to be added in v2.0)
```

---

*Document status: v2.0-exploration preliminary findings.*  
*Next step: add `scripts/dimensionality_analysis.py` with reproducible SMACOF and stress-curve generation.*

---

## Errata and revision (post-v0.7.9 review)

Reproduce everything below with
`python scripts/tree_analysis.py --corpus data/pilot_corpus_n10.json --output-dir output/tree_analysis`
(seed 0; results in `output/tree_analysis/results.md`).

### E1. Stress at k >= 5 is largely a parameter-count effect

For n = 10 implementations there are 45 pairwise distances. An embedding in k
dimensions has `n*k - k(k+1)/2` free parameters (coordinates minus rigid
motions):

| k | free parameters | distances | SMACOF stress-1 (real) | shuffled-distance null | random-metric null |
|---|---|---|---|---|---|
| 2 | 17 | 45 | 0.262 | 0.263 | 0.257 |
| 3 | 24 | 45 | 0.169 | 0.156 | 0.157 |
| 5 | 35 | 45 | 0.075 | 0.060 | 0.067 |
| 7 | 42 | 45 | 0.037 | 0.019 | 0.025 |

Nulls are random matrices matched to the observed mean and sd of distances.
The real corpus is **not distinguishable from them at any k** (slightly worse at
k >= 3). The statements above that k = 5 gives "good" and k = 7 "excellent"
stress should be read as a consequence of fitting 35-42 parameters to 45 data
points, not as evidence of 5-7 intrinsic dimensions. This applies to the
low-dimensional *Euclidean embedding*; it is not a statement that the distance
function lacks information (see E4).

### E2. The non-Euclidean claim (section 5) does not reproduce

On the current code and `data/pilot_corpus_n10.json` (n = 10 snapshot), the double-centred D^2 matrix
has no negative eigenvalues (positive mass 2.934, negative mass 0.000), so D is
exactly embeddable in R^9. The negative eigenvalues cited in section 5 were
probably produced by an earlier distance definition (pre-v0.7.8 pair-normalised
GED) or an earlier corpus. The "structural, not reducible" argument should be
struck unless it is reproduced. Note that D is a *mean* of component distances,
so Euclidean embeddability is not guaranteed in general; recheck whenever the
corpus changes. **Update (n = 20):** a small negative
eigenvalue does appear (mass 0.09 % of the positive mass), confirming that
embeddability is corpus-dependent, but the effect is negligible and does not
explain the stress.

### E3. Distances are concentrated (near-simplex geometry)

Range 0.557-0.954, mean 0.800, CV 0.138. The eigenvalue spectrum is flat
(first three components: 56.3% of variance; a regular 9-simplex gives 33%). The
corpus was sampled for maximum architectural diversity, which produces exactly
this geometry. Corpus expansion with close relatives (clang, PyPy, GraalVM,
Scala) is the intended remedy.

### E4. The corpus has tree-like structure

Average-linkage cophenetic correlation is 0.891. Against random *metric* nulls
(5-, 10- and 40-D point clouds matched to mean/sd) the p-values are 0.024, 0.016
and 0.003; the shuffled-distance null (p < 0.0005) is not a valid metric and
should not be used as the headline. Leave-one-out correlations range 0.84-0.92.
The recovered tree groups {gcc, rustc, ocaml, hotspot} (+ coq nearby),
{cpython, luajit, erlang_otp}, and isolates ghc and swi_prolog, which agrees
with the expectations in `specs/phase_IV_hybrid_geometry.md`. `tree.nwk` and
`dendrogram.png` are in `output/tree_analysis/`.

### E5. Caution on the "PC3 = lazy-evaluation axis" interpretation

PC3 loadings of +/-0.151 on several F-CONTROL / F-COMPILATION features equal
1/sqrt(44), and GHC has exactly 44 nonzero features, 18 of which are nonzero for
no other implementation. This is consistent with PC3 being a GHC indicator
variable rather than a continuous architectural axis. The leave-one-out test in
ROADMAP v3.0 (remove GHC, check the axis) is required before PC3 is reported as
an architectural finding.

### Revised verdict

3-D remains worthwhile as an exploratory view (SMACOF, with stress annotated and
the null baseline shown), but the corpus is better described as a **hierarchy**
than as a map. The primary representation for v2.0 should be the tree; 3-D is
secondary.

### E0. Stress scoring rule standardised

The original table scored PCA and classical MDS after dividing projected
distances by their maximum, but reported SMACOF's internal stress. Projected
distances were therefore not on a common scale with the GEO-LANG distances.
All three methods are now scored after rescaling by the least-squares scalar
fit (`scripts/dimensionality_analysis.py`, `scripts/validate_pca.py`). Effect:

| k | PCA (old -> new) | cMDS (old -> new) | SMACOF (old -> new) |
|---|---|---|---|
| 2 | 0.529 -> 0.458 | 0.427 -> 0.372 | 0.262 -> 0.262 |
| 3 | 0.391 -> 0.326 | 0.302 -> 0.271 | 0.173 -> 0.173 |
| 5 | 0.261 -> 0.245 | 0.136 -> 0.124 | 0.075 -> 0.075 |

Spearman rho is unchanged (rank-based). The published 2-D PCA stress-1 of 0.53
(README, ROADMAP, MILESTONE_v0.8) is restated as 0.46. Every verdict ("poor",
"fair") is unchanged, and the ordering SMACOF < cMDS < PCA is unchanged because
SMACOF optimises stress directly.

### E6. PCA axes and SMACOF coordinates are different objects

Principal components are linear combinations of standardised binary features, so
their loadings are interpretable. SMACOF and classical-MDS coordinates are
derived from the distance matrix alone: they have no feature loadings and are
defined only up to rotation and reflection. Therefore:

- "PC3 is the lazy-evaluation axis" is a statement about **PCA coordinates only**
  (and see E5 for why it may be a GHC indicator).
- No axis of a SMACOF embedding may be labelled architecturally without
  projecting features onto it (property fitting) and testing the fit.
- Statements in this document that SMACOF k = 3 "fixes" or "partially fixes"
  the GHC misplacement combine the two and should be read as: GHC is separated
  in PCA coordinates by PC3; SMACOF's lower stress is a separate fact.
- The PCA-vs-SMACOF stress gap partly reflects objective (variance vs stress),
  not geometry.

### E7. Corpus size and validation limitations

- **n = 10 implementations, 45 distances.** Corpus selected for maximal
  architectural diversity by the research lead; not a random or representative
  sample. Close relatives (derivatives) are absent, so the derivative/scaffold
  hypothesis is untested.
- **Embedding claims are underpowered:** free parameters approach the number of
  distances for k >= 5 (E1); stress is not distinguishable from matched nulls.
- **Tree result is moderate:** cophenetic r = 0.891, p = 0.003-0.024 against
  random-metric nulls (E4). Nulls are matched only on mean and sd of distances.
- **No independent validation:** `scripts/expert_validation.py` uses a pilot
  judgment set assigned by the research lead (internal consistency only).
- **Evidence limits:** only VERIFIED values enter pairwise comparisons; equal
  dimension weights are a first-order approximation (sensitivity analysis is a
  separate, open v0.8 item).
- **Single corpus version, single seed (0)** for null draws; results are
  reproducible but not yet replicated on a second corpus.
