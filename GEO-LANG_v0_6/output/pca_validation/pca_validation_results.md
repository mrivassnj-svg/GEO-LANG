# GEO-LANG PCA Validation Results

**Generated:** v0.7.9  
**Script:** `scripts/validate_pca.py`  
**Corpus:** `data/pilot_corpus.json` (10 implementations, 45 pairs)  
**Method:** PCA via SVD of standardised feature vectors; GEO-LANG pairwise distances vs
projected Euclidean distances in 2-D PCA space.

---

## Summary statistics

| Metric | Value | Interpretation |
|--------|-------|----------------|
| PCA variance explained (PC1) | 17.7 % | |
| PCA variance explained (PC2) | 14.7 % | |
| Total variance explained (PC1+PC2) | **32.3 %** | Low — 2-D captures only a third of variation |
| Spearman ρ (original vs projected) | **0.6096** | ⚠ Poor rank preservation |
| Kruskal stress-1 | **0.5290** | ⚠ Poor fit — well above 0.10 threshold |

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

Kruskal stress-1 of 0.53 is in the "poor" range (threshold: σ < 0.10 for good,
σ < 0.20 for fair).  This means the average squared distortion is about 53 % of
the average squared original distance.  Pairs that are distant in the original
space may appear close in the 2-D view, and vice versa.

The five most distorted pairs confirm this — GHC appears very close to OCaml
in 2-D (projected distance 0.017) but their true GEO-LANG distance is 0.756.
Similarly, LuaJIT and Erlang/OTP appear almost identical in 2-D (0.032) but
have an actual distance of 0.692.

---

## Most distorted pairs

| Pair | GEO-LANG distance | 2-D projected (norm) | Absolute error |
|------|------------------|-----------------------|----------------|
| ghc / ocaml | 0.7558 | 0.0170 | **0.7388** |
| ghc / hotspot | 0.8370 | 0.1000 | **0.7370** |
| gcc / ghc | 0.8869 | 0.2101 | **0.6768** |
| luajit / erlang_otp | 0.6917 | 0.0324 | **0.6593** |
| ghc / luajit | 0.8887 | 0.2488 | **0.6399** |

GHC is systematically misplaced: it appears close to OCaml, HotSpot, and LuaJIT
in 2-D despite being architecturally distant from all three.  This is because
GHC's encoding activates a distinctive set of dimensions (lazy evaluation,
STG intermediate representation, parallel GC, continuation-passing compilation)
that project onto PCs 3+ rather than onto PC1 or PC2.

---

## All 45 pairwise distances

| Pair | GEO-LANG d | 2-D projected (norm) |
|------|-----------|----------------------|
| gcc / cpython | 0.8598 | 0.3583 |
| gcc / ghc | 0.8869 | 0.2101 |
| gcc / swi_prolog | 0.9535 | 0.7679 |
| gcc / luajit | 0.8776 | 0.3804 |
| gcc / coq | 0.8083 | 0.8187 |
| gcc / ocaml | 0.6709 | 0.1933 |
| gcc / rustc | 0.5565 | 0.1892 |
| gcc / hotspot | 0.6680 | 0.1194 |
| gcc / erlang_otp | 0.9262 | 0.3509 |
| cpython / ghc | 0.8967 | 0.3419 |
| cpython / swi_prolog | 0.9020 | 0.4599 |
| cpython / luajit | 0.6875 | 0.1980 |
| cpython / coq | 0.9271 | 0.6802 |
| cpython / ocaml | 0.8623 | 0.3407 |
| cpython / rustc | 0.8352 | 0.5421 |
| cpython / hotspot | 0.8201 | 0.3018 |
| cpython / erlang_otp | 0.6887 | 0.1766 |
| ghc / swi_prolog | 0.9542 | 0.8008 |
| ghc / luajit | 0.8887 | 0.2488 |
| ghc / coq | 0.8383 | 0.6160 |
| ghc / ocaml | 0.7558 | 0.0170 |
| ghc / rustc | 0.8135 | 0.2943 |
| ghc / hotspot | 0.8370 | 0.1000 |
| ghc / erlang_otp | 0.8184 | 0.2314 |
| swi_prolog / luajit | 0.8998 | 0.6247 |
| swi_prolog / coq | 0.9241 | 1.0000 |
| swi_prolog / ocaml | 0.9122 | 0.7983 |
| swi_prolog / rustc | 0.9500 | 0.9562 |
| swi_prolog / hotspot | 0.9282 | 0.7480 |
| swi_prolog / erlang_otp | 0.8608 | 0.6161 |
| luajit / coq | 0.7609 | 0.4966 |
| luajit / ocaml | 0.7225 | 0.2576 |
| luajit / rustc | 0.8141 | 0.5266 |
| luajit / hotspot | 0.7928 | 0.2735 |
| luajit / erlang_otp | 0.6917 | 0.0324 |
| coq / ocaml | 0.6693 | 0.6328 |
| coq / rustc | 0.7586 | 0.8956 |
| coq / hotspot | 0.8280 | 0.6993 |
| coq / erlang_otp | 0.7923 | 0.5274 |
| ocaml / rustc | 0.5579 | 0.2800 |
| ocaml / hotspot | 0.5885 | 0.0851 |
| ocaml / erlang_otp | 0.7254 | 0.2385 |
| rustc / hotspot | 0.5575 | 0.2562 |
| rustc / erlang_otp | 0.7978 | 0.5017 |
| hotspot / erlang_otp | 0.7313 | 0.2469 |

Raw CSV: `shepard_data.csv` (same directory as this file).

---

## Recommended next steps

1. **Do not use the 2-D PCA plot in any publication or report** as a proxy for
   architectural similarity.  Label it explicitly as a low-fidelity overview.
2. Try **t-SNE or UMAP** (non-linear dimensionality reduction) with
   `n_components=2`; these may better preserve local distance structure.
3. Report the **3-D Kruskal stress** to determine whether three components
   would give acceptable fit (σ < 0.10 target).
4. For any structural claim about closeness, cite GEO-LANG distances directly;
   do not rely on visual proximity in the 2-D plot.
