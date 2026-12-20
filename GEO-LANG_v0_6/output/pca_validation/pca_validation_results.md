# GEO-LANG PCA Validation Results

**Generated:** v0.7.9 (numbers regenerated post-review with the standardised scaling rule)  
**Script:** `scripts/validate_pca.py`  
**Corpus:** `data/pilot_corpus.json` (10 implementations, 45 pairs)  
**Method:** PCA via SVD of standardised feature vectors; GEO-LANG pairwise distances vs
projected Euclidean distances in 2-D PCA space.  Projected distances are rescaled by the
least-squares scalar fit to the GEO-LANG distances before scoring (Spearman ρ is
scale-free).  The v0.7.9 publication divided by max(projected) instead, which gave
stress-1 = 0.5290; see Errata E0 in `../dimensionality_investigation.md`.

---

## Summary statistics

| Metric | Value | Interpretation |
|--------|-------|----------------|
| PCA variance explained (PC1) | 17.7 % | |
| PCA variance explained (PC2) | 14.7 % | |
| Total variance explained (PC1+PC2) | **32.3 %** | Low — 2-D captures only a third of variation |
| Spearman ρ (original vs projected) | **0.6096** | ⚠ Poor rank preservation |
| Kruskal stress-1 | **0.4578** | ⚠ Poor fit — well above 0.10 threshold |

**Verdict:** The 2-D PCA projection is **not a reliable representation** of
GEO-LANG architectural distances.  It must not be used to infer precise
similarity between implementations.  It is useful only for identifying
qualitative clusters of related implementations.

---

## Interpretation

### Why is the stress so high?

GEO-LANG encodes 8 architectural dimensions in a high-dimensional mixed space
(SET × CAT × SET_REL × DGRAPH × GRAPH × SET_REL × REL × SEM).  The combined
feature vector length is several hundred binary/float entries.  PCA finds a
linear 2-D subspace that maximises variance.  When only 32.3 % of variance is
captured, pair distances in 2-D are systematically distorted.

The 10 implementations in the pilot corpus span very different parts of this
space (AOT compilers, bytecode VMs, proof assistants, actor runtimes), making
it especially unlikely that a 2-D projection would preserve all pairwise
relationships.

### What the stress means for the visualisation

Kruskal stress-1 of 0.46 is in the "poor" range (threshold: σ < 0.10 for good,
σ < 0.20 for fair).  This means the average squared distortion is about 46 % of
the average squared original distance.  Pairs that are distant in the original
space may appear close in the 2-D view, and vice versa.

The five most distorted pairs confirm this — GHC appears very close to OCaml
in 2-D (projected distance 0.024) but their true GEO-LANG distance is 0.756.
Similarly, LuaJIT and Erlang/OTP appear almost identical in 2-D (0.046) but
have an actual distance of 0.692.

---

## Most distorted pairs

| Pair | GEO-LANG distance | 2-D projected (norm) | Absolute error |
|------|------------------|-----------------------|----------------|
| ghc / ocaml | 0.7558 | 0.0242 | **0.7316** |
| ghc / hotspot | 0.8370 | 0.1426 | **0.6945** |
| luajit / erlang_otp | 0.6917 | 0.0462 | **0.6455** |
| gcc / ghc | 0.8869 | 0.2994 | **0.5875** |
| ghc / luajit | 0.8887 | 0.3546 | **0.5341** |

GHC is systematically misplaced: it appears close to OCaml, HotSpot, and LuaJIT
in 2-D despite being architecturally distant from all three.  This is because
GHC's encoding activates a distinctive set of dimensions (lazy evaluation,
STG intermediate representation, parallel GC, continuation-passing compilation)
that project onto PCs 3+ rather than onto PC1 or PC2.

---

## All 45 pairwise distances

| Pair | GEO-LANG d | 2-D projected (norm) |
|------|-----------|----------------------|
| gcc / cpython | 0.8598 | 0.5105 |
| gcc / ghc | 0.8869 | 0.2994 |
| gcc / swi_prolog | 0.9535 | 1.0942 |
| gcc / luajit | 0.8776 | 0.5421 |
| gcc / coq | 0.8083 | 1.1666 |
| gcc / ocaml | 0.6709 | 0.2754 |
| gcc / rustc | 0.5565 | 0.2696 |
| gcc / hotspot | 0.6680 | 0.1702 |
| gcc / erlang_otp | 0.9262 | 0.5001 |
| cpython / ghc | 0.8967 | 0.4872 |
| cpython / swi_prolog | 0.9020 | 0.6554 |
| cpython / luajit | 0.6875 | 0.2822 |
| cpython / coq | 0.9271 | 0.9693 |
| cpython / ocaml | 0.8623 | 0.4855 |
| cpython / rustc | 0.8352 | 0.7725 |
| cpython / hotspot | 0.8201 | 0.4301 |
| cpython / erlang_otp | 0.6887 | 0.2516 |
| ghc / swi_prolog | 0.9542 | 1.1412 |
| ghc / luajit | 0.8887 | 0.3546 |
| ghc / coq | 0.8383 | 0.8779 |
| ghc / ocaml | 0.7558 | 0.0242 |
| ghc / rustc | 0.8135 | 0.4194 |
| ghc / hotspot | 0.8370 | 0.1426 |
| ghc / erlang_otp | 0.8184 | 0.3297 |
| swi_prolog / luajit | 0.8998 | 0.8902 |
| swi_prolog / coq | 0.9241 | 1.4250 |
| swi_prolog / ocaml | 0.9122 | 1.1376 |
| swi_prolog / rustc | 0.9500 | 1.3626 |
| swi_prolog / hotspot | 0.9282 | 1.0659 |
| swi_prolog / erlang_otp | 0.8608 | 0.8780 |
| luajit / coq | 0.7609 | 0.7076 |
| luajit / ocaml | 0.7225 | 0.3670 |
| luajit / rustc | 0.8141 | 0.7504 |
| luajit / hotspot | 0.7928 | 0.3897 |
| luajit / erlang_otp | 0.6917 | 0.0462 |
| coq / ocaml | 0.6693 | 0.9018 |
| coq / rustc | 0.7586 | 1.2762 |
| coq / hotspot | 0.8280 | 0.9965 |
| coq / erlang_otp | 0.7923 | 0.7515 |
| ocaml / rustc | 0.5579 | 0.3991 |
| ocaml / hotspot | 0.5885 | 0.1212 |
| ocaml / erlang_otp | 0.7254 | 0.3398 |
| rustc / hotspot | 0.5575 | 0.3651 |
| rustc / erlang_otp | 0.7978 | 0.7150 |
| hotspot / erlang_otp | 0.7313 | 0.3518 |

Raw CSV: `shepard_data.csv` (same directory as this file).

---

## Recommended next steps

1. **Do not use the 2-D PCA plot in any publication or report** as a proxy for
   architectural similarity.  Label it explicitly as a low-fidelity overview.
2. Try **t-SNE or UMAP** (non-linear dimensionality reduction) with
   `n_components=2`; these may better preserve local distance structure.
3. 3-D stress has since been measured (`../dimensionality_investigation.md`); note that
   stress alone is not evidence without a null baseline (`../tree_analysis/results.md`).
4. For any structural claim about closeness, cite GEO-LANG distances directly;
   do not rely on visual proximity in the 2-D plot.
