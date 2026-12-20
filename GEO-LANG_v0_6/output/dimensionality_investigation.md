# GEO-LANG — 3-D Dimensionality Investigation Results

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

Three methods were compared: PCA (linear, maximises variance), classical MDS
(double-centering of distance matrix), and SMACOF (metric MDS, directly
minimises Kruskal stress-1).

| k | PCA stress-1 | PCA ρ | Classical MDS stress-1 | SMACOF stress-1 | SMACOF ρ |
|---|-------------|-------|------------------------|-----------------|----------|
| 1 | 0.666 | 0.636 | 0.526 | 0.451 | 0.645 |
| 2 | 0.529 | 0.610 | 0.427 | 0.262 | 0.747 |
| **3** | **0.391** | **0.734** | **0.302** | **0.173** | **0.756** |
| 4 | 0.320 | 0.765 | 0.215 | 0.112 | 0.854 |
| 5 | 0.261 | 0.715 | 0.136 | 0.075 | 0.917 |
| 6 | 0.219 | 0.708 | 0.101 | 0.052 | 0.945 |
| 7 | 0.165 | 0.721 | 0.069 | 0.037 | 0.967 |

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

2. **Use SMACOF, not PCA.** SMACOF at k=3 gives σ = 0.173 vs PCA's σ = 0.391.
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
