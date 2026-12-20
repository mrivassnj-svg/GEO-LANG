"""
validate_pca.py — Shepard diagram and distance-preservation analysis for PCA.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/validate_pca.py [--corpus PATH] [--output DIR] [--no-show]

What it measures
----------------
PCA projects the N-dimensional GEO-LANG feature vectors onto 2 principal
components.  Projected Euclidean distances are NOT the same as the original
GEO-LANG architectural distances.  This script quantifies the distortion.

Outputs:
1. Shepard diagram: scatter plot of original distance (x) vs projected
   Euclidean distance (y).  A perfect projection would be a diagonal line.
   Stress (deviation from diagonal) indicates how much information is lost.

2. Spearman rank correlation ρ between pairwise original distances and
   projected distances.  ρ = 1.0 means ranking is perfectly preserved;
   ρ < 0.8 means the 2-D view misorders many pairs.

3. Kruskal stress (normalised): σ = sqrt(Σ(d_orig - s·d_proj)² / Σ d_orig²), where s is the
   least-squares scalar fit (scale convention standardised post-v0.7.9; the earlier
   max-normalisation overstated stress for PCA, e.g. 0.529 vs 0.458 at k = 2).
   σ < 0.05 = excellent fit; σ < 0.10 = good; σ < 0.20 = fair; σ ≥ 0.20 = poor.

Dependencies: stdlib only for core logic; matplotlib for the plot.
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
# Pure-Python helpers
# ---------------------------------------------------------------------------

def _mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def _rank_list(values):
    n = len(values)
    indexed = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j < n - 1 and values[indexed[j]] == values[indexed[j + 1]]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k]] = avg_rank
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
    """Scale d_proj by s = sum(o*p) / sum(p*p), the least-squares scalar fit to d_orig.

    Kruskal stress-1 is only meaningful when projected distances are on the same
    scale as the originals.  Dividing by max(d_proj) (the previous convention)
    inflates stress for methods whose coordinates are not already distance-scaled.
    """
    den = sum(p * p for p in d_proj)
    if den == 0:
        return list(d_proj)
    s = sum(o * p for o, p in zip(d_orig, d_proj)) / den
    return [s * p for p in d_proj]


def _kruskal_stress(d_orig, d_proj):
    """Kruskal stress-1: sqrt(Σ(d_orig - d_proj)² / Σ d_orig²)."""
    num = sum((o - p) ** 2 for o, p in zip(d_orig, d_proj))
    den = sum(o ** 2 for o in d_orig)
    if den == 0:
        return 0.0
    return math.sqrt(num / den)


def _euclidean(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------

def run_shepard_analysis(corpus, coords):
    """
    Compute Shepard analysis between GEO-LANG pairwise distances and
    projected Euclidean distances in 2-D PCA space.

    Parameters
    ----------
    corpus: Corpus
    coords: list of (x, y) PCA coordinates, one per impl in corpus.impl_ids order

    Returns
    -------
    dict with keys: pairs, d_orig, d_proj, spearman_rho, kruskal_stress
    """
    from geolang.compare import compare_all_pairs

    ids = list(corpus.impl_ids)
    id_to_coord = {iid: coords[i] for i, iid in enumerate(ids)}

    pairs_data = compare_all_pairs(corpus)
    pair_labels = []
    d_orig = []
    d_proj = []

    for r in pairs_data:
        if r.score is None:
            continue
        a, b = r.impl_id_a, r.impl_id_b
        if a not in id_to_coord or b not in id_to_coord:
            continue
        pair_labels.append(f"{a}/{b}")
        d_orig.append(r.score)
        d_proj.append(_euclidean(id_to_coord[a], id_to_coord[b]))

    # Rescale projected distances by the least-squares scalar so that the
    # comparison is independent of the (arbitrary) coordinate scale.  The same
    # rule is used for every method in dimensionality_analysis.py.
    d_proj_norm = _optimal_scale(d_orig, d_proj)

    rho = _spearman(d_orig, d_proj_norm)
    stress = _kruskal_stress(d_orig, d_proj_norm)

    return {
        "pairs": pair_labels,
        "d_orig": d_orig,
        "d_proj": d_proj,
        "d_proj_norm": d_proj_norm,
        "spearman_rho": rho,
        "kruskal_stress": stress,
    }


def print_report(result):
    print()
    print("=" * 60)
    print("GEO-LANG PCA Validation — Shepard Analysis")
    print("=" * 60)
    print()
    rho = result["spearman_rho"]
    stress = result["kruskal_stress"]
    n = len(result["pairs"])

    print(f"  Pairs compared:       {n}")
    print(f"  Spearman ρ:           {rho:.4f}", end="  ")
    if rho >= 0.90:
        print("(excellent rank preservation)")
    elif rho >= 0.80:
        print("(good)")
    elif rho >= 0.70:
        print("(fair — some re-ordering)")
    else:
        print("⚠ (poor — 2-D projection distorts rankings significantly)")

    print(f"  Kruskal stress-1:     {stress:.4f}", end="  ")
    if stress < 0.05:
        print("(excellent fit)")
    elif stress < 0.10:
        print("(good)")
    elif stress < 0.20:
        print("(fair)")
    else:
        print("⚠ (poor — 2-D projection is not representative)")

    print()
    print("  Interpretation:")
    print("  Spearman ρ measures whether the 2-D ranking of pairs matches")
    print("  the GEO-LANG ranking.  Kruskal stress measures absolute distortion.")
    print("  High stress indicates the 2-D view should not be used to infer")
    print("  exact GEO-LANG distances — only qualitative clusters.")
    print()

    # Print worst-distorted pairs
    pairs = result["pairs"]
    d_o = result["d_orig"]
    d_p = result["d_proj_norm"]
    deviations = [(abs(d_o[i] - d_p[i]), pairs[i], d_o[i], d_p[i]) for i in range(n)]
    deviations.sort(reverse=True)
    print("  Top 5 most distorted pairs:")
    for dev, label, do, dp in deviations[:5]:
        print(f"    {label:<40} orig={do:.4f}  proj={dp:.4f}  Δ={dev:.4f}")
    print()


def save_csv(result, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair", "d_original", "d_projected", "d_projected_norm"])
        for pair, do, dp, dpn in zip(
            result["pairs"], result["d_orig"], result["d_proj"], result["d_proj_norm"]
        ):
            w.writerow([pair, f"{do:.8f}", f"{dp:.8f}", f"{dpn:.8f}"])
    print(f"CSV saved to: {path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="GEO-LANG PCA Shepard diagram and distance-preservation analysis"
    )
    parser.add_argument("--corpus", type=Path, default=_ROOT / "data" / "pilot_corpus.json")
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()

    from geolang.corpus import Corpus
    from geolang.embed import encode_record
    from geolang.model import DIMENSIONS
    from geolang.taxonomy import get_vocabulary_for_dimension

    corpus = Corpus.load(str(args.corpus))
    ids = list(corpus.impl_ids)
    shared_vocabs = {d: get_vocabulary_for_dimension(d) for d in DIMENSIONS}
    encoded = [encode_record(corpus[iid], vocabularies=shared_vocabs) for iid in ids]
    vectors = [e.vector for e in encoded]

    # Compute PCA coords
    try:
        import numpy as np
        X = np.array(vectors, dtype=float)
        std = X.std(axis=0)
        X = X[:, std > 1e-12]
        X = (X - X.mean(axis=0)) / np.where(X.std(axis=0) > 1e-12, X.std(axis=0), 1.0)
        U, S, Vt = np.linalg.svd(X, full_matrices=False)
        coords = [(float(U[i, 0] * S[0]), float(U[i, 1] * S[1])) for i in range(len(ids))]
        pct_var = S[:2] ** 2 / (S ** 2).sum() * 100
        print(f"PCA variance explained: PC1={pct_var[0]:.1f}%  PC2={pct_var[1]:.1f}%  "
              f"total={pct_var.sum():.1f}%")
    except ImportError:
        from plot_pca import pca_2d
        coords = pca_2d(vectors)
        pct_var = None

    result = run_shepard_analysis(corpus, coords)
    print_report(result)

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        save_csv(result, args.output_dir / "shepard_data.csv")

    # Shepard plot
    try:
        import matplotlib.pyplot as plt
        import numpy as np

        d_orig = result["d_orig"]
        d_proj_norm = result["d_proj_norm"]
        rho = result["spearman_rho"]
        stress = result["kruskal_stress"]

        fig, ax = plt.subplots(figsize=(7, 6))

        ax.scatter(
            d_orig, d_proj_norm,
            s=55, color="#3b82d4", alpha=0.75,
            edgecolors="#1e3a5f", linewidths=0.5, zorder=3,
        )

        # --- Diagonal: ideal 1:1 fit (zoomed range only) ---
        x_lo, x_hi = 0.45, 1.05
        ax.plot(
            [x_lo, x_hi], [x_lo, x_hi],
            color="#e5e7eb", linewidth=1.2, linestyle="-",
            zorder=1, label="Ideal 1:1 fit",
        )

        # --- OLS trendline to make the upward correlation visible ---
        x_arr = np.array(d_orig)
        y_arr = np.array(d_proj_norm)
        m, b = np.polyfit(x_arr, y_arr, 1)
        x_trend = np.linspace(x_lo, x_hi, 200)
        ax.plot(
            x_trend, m * x_trend + b,
            color="#e5a000", linewidth=1.5, linestyle="--",
            zorder=2, label=f"OLS trend  (ρ = {rho:.3f})",
        )

        # --- Zoom so dots fill the frame ---
        ax.set_xlim(x_lo, x_hi)
        ax.set_ylim(-0.05, 1.08)

        # --- Axis labels with intuition ---
        ax.set_xlabel(
            "Architectural distance — original GEO-LANG space\n"
            "(lower = more similar)",
            fontsize=10,
        )
        ax.set_ylabel(
            "Euclidean distance — 2-D PCA projection (normalised)",
            fontsize=10,
        )

        # --- Title: plain English for non-technical audiences ---
        ax.set_title(
            f"Shepard Diagram  —  Spearman ρ = {rho:.3f}  |  "
            f"Distortion (stress) = {stress:.3f}  (high)",
            fontsize=11,
        )

        ax.legend(fontsize=9, loc="upper left", framealpha=0.9, edgecolor="#e5e7eb")
        ax.set_facecolor("#fafbfc")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.yaxis.grid(True, linestyle=":", color="#e5e7eb", linewidth=0.6, zorder=0)
        ax.set_axisbelow(True)

        fig.tight_layout()

        if args.output_dir:
            fig.savefig(args.output_dir / "shepard_diagram.png", dpi=150, bbox_inches="tight")
            print(f"Plot saved to: {args.output_dir / 'shepard_diagram.png'}")
        if not args.no_show:
            plt.show()
        else:
            plt.close()
    except ImportError:
        print("matplotlib / numpy not installed — skipping plot (CSV data saved)")


if __name__ == "__main__":
    main()
