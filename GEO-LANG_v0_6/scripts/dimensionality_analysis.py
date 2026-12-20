"""
dimensionality_analysis.py — Stress-curve analysis across k=1..N dimensions.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/dimensionality_analysis.py [--corpus PATH] [--max-k 8] [--output-dir DIR]

What it measures
----------------
Computes Kruskal stress-1 and Spearman rank correlation across k=1..max_k
dimensions using three methods:

  PCA       — linear; maximises explained variance (not stress)
  cMDS      — classical MDS via double-centering; assumes Euclidean embedding
  SMACOF    — metric MDS; directly minimises Kruskal stress (best stress at every k)

Outputs a stress-vs-k table and (if matplotlib is available) a stress curve plot.
The elbow of the stress curve identifies the minimum useful dimensionality.

Scoring rule
------------
All three methods are scored identically: projected distances are rescaled by
the least-squares scalar fit to the GEO-LANG distances before computing Kruskal
stress-1.  Spearman rho is rank-based and unaffected.  This replaces the earlier
max-normalisation (see output/dimensionality_investigation.md, Errata E0).
Null baselines and free-parameter counts: scripts/tree_analysis.py.

Findings (pilot corpus, 10 implementations, 45 pairs)
------------------------------------------------------
No clean elbow through k=7. SMACOF reaches "good" (σ < 0.10) only at k=7.
3-D SMACOF gives σ = 0.173 (fair) — a real improvement over 2-D (σ = 0.262)
but not sufficient for quantitative claims.

PC3 is interpretable: the lazy-evaluation / functional-compilation axis.
GHC's outlier position on PC3 explains its misplacement in the 2-D PCA view.

See output/dimensionality_investigation.md for the full analysis.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _rank_list(values):
    n = len(values)
    indexed = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j < n - 1 and values[indexed[j]] == values[indexed[j + 1]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k]] = avg
        i = j + 1
    return ranks


def _spearman(xs, ys):
    n = len(xs)
    if n < 2:
        return float("nan")
    rx, ry = _rank_list(xs), _rank_list(ys)
    d2 = sum((rx[i] - ry[i]) ** 2 for i in range(n))
    return 1.0 - 6.0 * d2 / (n * (n * n - 1))


def _optimal_scale(d_orig, d_proj):
    """Scale d_proj by the least-squares scalar s = sum(o*p) / sum(p*p).

    Standardised scoring rule (post-v0.7.9).  The previous convention divided
    projected distances by their maximum, which is not scale-matched to d_orig
    and inflated PCA / classical-MDS stress (PCA k=2: 0.529 -> 0.458).
    """
    den = sum(p * p for p in d_proj)
    if den == 0:
        return list(d_proj)
    s = sum(o * p for o, p in zip(d_orig, d_proj)) / den
    return [s * p for p in d_proj]


def _kruskal_stress(d_orig, d_proj):
    """Kruskal stress-1: sqrt(sum(d_o - d_p)^2 / sum(d_o^2))."""
    num = sum((o - p) ** 2 for o, p in zip(d_orig, d_proj))
    den = sum(o ** 2 for o in d_orig)
    return math.sqrt(num / den) if den > 0 else 0.0


def _quality(stress):
    if stress < 0.05:
        return "excellent"
    if stress < 0.10:
        return "good"
    if stress < 0.20:
        return "fair"
    if stress < 0.30:
        return "poor"
    return "very poor"


# ---------------------------------------------------------------------------
# Dimensionality methods
# ---------------------------------------------------------------------------

def pca_coords(X_std, k):
    """PCA via SVD. Returns (coords, pct_variance_explained)."""
    import numpy as np
    U, S, Vt = np.linalg.svd(X_std, full_matrices=False)
    total = (S ** 2).sum()
    coords = U[:, :k] * S[:k]
    pct = float((S[:k] ** 2).sum() / total * 100) if total > 0 else 0.0
    return coords, pct


def classical_mds_coords(D, k):
    """Classical MDS via double-centering. Returns coords."""
    import numpy as np
    n = D.shape[0]
    D2 = D ** 2
    H = np.eye(n) - np.ones((n, n)) / n
    B = -0.5 * H @ D2 @ H
    eigvals, eigvecs = np.linalg.eigh(B)
    idx = eigvals.argsort()[::-1]
    eigvals = eigvals[idx]
    eigvecs = eigvecs[:, idx]
    actual_k = min(k, int((eigvals > 0).sum()))
    if actual_k == 0:
        return np.zeros((n, k))
    coords = eigvecs[:, :actual_k] * np.sqrt(eigvals[:actual_k])
    if actual_k < k:
        import numpy as np
        coords = np.hstack([coords, np.zeros((n, k - actual_k))])
    return coords


def smacof_coords(D, k, max_iter=500, tol=1e-5, random_seed=42):
    """
    SMACOF (Scaling by MAjorizing a COmplicated Function).
    Directly minimises Kruskal stress-1.
    Returns (coords, stress).
    """
    import numpy as np

    n = D.shape[0]
    # Initialise from classical MDS
    coords = classical_mds_coords(D, k)

    def _stress(X):
        s = 0.0
        den = 0.0
        for i in range(n):
            for j in range(i + 1, n):
                diff = X[i] - X[j]
                dp = math.sqrt(float(np.dot(diff, diff)))
                s += (D[i, j] - dp) ** 2
                den += D[i, j] ** 2
        return math.sqrt(s / den) if den > 0 else 0.0

    prev_stress = _stress(coords)

    for _ in range(max_iter):
        # Compute projected distances
        d_proj = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                if i != j:
                    diff = coords[i] - coords[j]
                    d_proj[i, j] = max(math.sqrt(float(np.dot(diff, diff))), 1e-10)

        # Guttman transform
        B = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                if i != j:
                    B[i, j] = -D[i, j] / d_proj[i, j]
            B[i, i] = -B[i, :].sum()

        coords = (B @ coords) / n
        new_stress = _stress(coords)

        if abs(prev_stress - new_stress) < tol:
            break
        prev_stress = new_stress

    return coords, prev_stress


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------

def run_analysis(corpus, max_k=8):
    """
    Compute stress-vs-k for PCA, classical MDS, and SMACOF.
    Returns list of dicts with keys: k, pca_stress, cmds_stress, smacof_stress,
    pca_rho, cmds_rho, smacof_rho, pca_pct_var.
    """
    import numpy as np
    from geolang.compare import compare_all_pairs
    from geolang.embed import encode_record
    from geolang.model import DIMENSIONS
    from geolang.taxonomy import get_vocabulary_for_dimension

    ids = list(corpus.impl_ids)
    n = len(ids)

    shared_vocabs = {d: get_vocabulary_for_dimension(d) for d in DIMENSIONS}
    encoded = [encode_record(corpus[iid], vocabularies=shared_vocabs) for iid in ids]
    vectors = [e.vector for e in encoded]

    # Standardise feature matrix
    X = np.array(vectors, dtype=float)
    std = X.std(axis=0)
    X_std = X[:, std > 1e-12]
    X_std = (X_std - X_std.mean(axis=0)) / np.where(X_std.std(axis=0) > 1e-12, X_std.std(axis=0), 1.0)

    # GEO-LANG pairwise distance matrix
    pairs_data = compare_all_pairs(corpus)
    d_dict = {}
    for r in pairs_data:
        if r.score is not None:
            d_dict[(r.impl_id_a, r.impl_id_b)] = r.score
            d_dict[(r.impl_id_b, r.impl_id_a)] = r.score

    D = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                D[i, j] = d_dict.get((ids[i], ids[j]), 1.0)

    pair_list = [(i, j, D[i, j]) for i in range(n) for j in range(i + 1, n)]
    d_geo = [p[2] for p in pair_list]

    def _proj_distances(coords):
        d_proj = []
        for i, j, _ in pair_list:
            diff = coords[i] - coords[j]
            d_proj.append(math.sqrt(float(np.dot(diff, diff))))
        # Same scoring rule for every method: least-squares scalar fit to d_geo.
        return _optimal_scale(d_geo, d_proj)

    results = []
    for k in range(1, max_k + 1):
        row = {"k": k}

        # PCA
        try:
            pca_c, pct_var = pca_coords(X_std, k)
            d_pca = _proj_distances(pca_c)
            row["pca_stress"] = _kruskal_stress(d_geo, d_pca)
            row["pca_rho"] = _spearman(d_geo, d_pca)
            row["pca_pct_var"] = pct_var
        except Exception:
            row["pca_stress"] = row["pca_rho"] = row["pca_pct_var"] = float("nan")

        # Classical MDS
        try:
            cmds_c = classical_mds_coords(D, k)
            d_cmds = _proj_distances(cmds_c)
            row["cmds_stress"] = _kruskal_stress(d_geo, d_cmds)
            row["cmds_rho"] = _spearman(d_geo, d_cmds)
        except Exception:
            row["cmds_stress"] = row["cmds_rho"] = float("nan")

        # SMACOF
        try:
            smacof_c, smacof_stress = smacof_coords(D, k)
            d_smacof = _proj_distances(smacof_c)
            row["smacof_stress"] = _kruskal_stress(d_geo, d_smacof)
            row["smacof_rho"] = _spearman(d_geo, d_smacof)
        except Exception:
            row["smacof_stress"] = row["smacof_rho"] = float("nan")

        results.append(row)
        # Progress
        print(f"  k={k} done: PCA σ={row['pca_stress']:.3f}  cMDS σ={row['cmds_stress']:.3f}"
              f"  SMACOF σ={row['smacof_stress']:.3f}")

    return results, ids, D, X_std


def print_report(results):
    print()
    print("=" * 82)
    print("GEO-LANG Dimensionality Investigation — Stress Curve")
    print("=" * 82)
    print(f"{'k':>3}  {'PCA σ':>8}  {'PCA ρ':>7}  {'%var':>5}  "
          f"{'cMDS σ':>8}  {'cMDS ρ':>7}  {'SMACOF σ':>9}  {'SMACOF ρ':>9}  {'Quality'}")
    print("-" * 82)
    for r in results:
        q = _quality(r["smacof_stress"])
        print(f"k={r['k']}  {r['pca_stress']:>8.4f}  {r['pca_rho']:>7.4f}  "
              f"{r['pca_pct_var']:>4.1f}%  "
              f"{r['cmds_stress']:>8.4f}  {r['cmds_rho']:>7.4f}  "
              f"{r['smacof_stress']:>9.4f}  {r['smacof_rho']:>9.4f}  {q}")
    print("=" * 82)
    print()
    print("Stress thresholds (Kruskal 1964): <0.05 excellent · <0.10 good · "
          "<0.20 fair · ≥0.20 poor")
    print()

    # Delta stress (SMACOF)
    print("Δ stress per added dimension (SMACOF):")
    prev = None
    for r in results:
        s = r["smacof_stress"]
        if prev is not None:
            delta = prev - s
            flag = "← worth it (Δ>0.02)" if delta > 0.02 else "← marginal"
            print(f"  k={r['k']-1}→{r['k']}: Δσ = {delta:+.4f}  {flag}")
        prev = s
    print()


def save_csv(results, path):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=results[0].keys())
        w.writeheader()
        for r in results:
            w.writerow({k: f"{v:.6f}" if isinstance(v, float) else v for k, v in r.items()})
    print(f"CSV saved: {path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="GEO-LANG stress-curve analysis across k=1..N dimensions"
    )
    parser.add_argument("--corpus", type=Path, default=_ROOT / "data" / "pilot_corpus.json")
    parser.add_argument("--max-k", type=int, default=8)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()

    from geolang.corpus import Corpus
    corpus = Corpus.load(str(args.corpus))
    n = len(list(corpus.impl_ids))
    max_k = min(args.max_k, n - 1)
    print(f"Corpus: {n} implementations, max_k={max_k}")

    results, ids, D, X_std = run_analysis(corpus, max_k)
    print_report(results)

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        save_csv(results, args.output_dir / "stress_curve.csv")

    # Plot
    try:
        import matplotlib.pyplot as plt
        import numpy as np

        ks = [r["k"] for r in results]
        pca_s = [r["pca_stress"] for r in results]
        cmds_s = [r["cmds_stress"] for r in results]
        smacof_s = [r["smacof_stress"] for r in results]

        fig, ax = plt.subplots(figsize=(8, 5))
        ax.plot(ks, pca_s, "o-", color="#e5a000", label="PCA", linewidth=1.5)
        ax.plot(ks, cmds_s, "s-", color="#3b82d4", label="Classical MDS", linewidth=1.5)
        ax.plot(ks, smacof_s, "^-", color="#2d8a4e", label="SMACOF", linewidth=2)

        for threshold, label, color in [(0.05, "excellent (0.05)", "#ccf0cc"),
                                         (0.10, "good (0.10)", "#d4edda"),
                                         (0.20, "fair (0.20)", "#fff3cd")]:
            ax.axhline(threshold, color=color, linestyle="--", linewidth=1,
                       alpha=0.8, label=f"σ = {label}")

        ax.set_xlabel("Number of dimensions k", fontsize=11)
        ax.set_ylabel("Kruskal stress-1", fontsize=11)
        ax.set_title("GEO-LANG — Stress vs Dimensionality", fontsize=12)
        ax.set_xticks(ks)
        ax.legend(fontsize=9)
        ax.set_facecolor("#fafbfc")
        fig.tight_layout()

        if args.output_dir:
            path = args.output_dir / "stress_curve.png"
            fig.savefig(path, dpi=150, bbox_inches="tight")
            print(f"Plot saved: {path}")
        if not args.no_show:
            plt.show()
        else:
            plt.close()
    except ImportError:
        print("matplotlib not available — skipping plot")


if __name__ == "__main__":
    main()
