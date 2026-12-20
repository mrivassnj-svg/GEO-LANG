"""
plot_stress_elbow.py — Stress-vs-dimensionality elbow curve.

Usage
-----
    cd GEO-LANG_v0_6

    # Fast: read pre-computed CSV (no recomputation)
    python scripts/plot_stress_elbow.py --csv output/dimensionality/stress_curve.csv

    # Full: recompute from corpus (slow — SMACOF takes ~60 s)
    python scripts/plot_stress_elbow.py [--corpus PATH] [--output PATH] [--no-show]

What it shows
-------------
Kruskal stress-1 (y) vs number of projection dimensions k (x) for three
methods: PCA, classical MDS, and SMACOF.  Horizontal threshold bands mark
"good" (σ < 0.10) and "excellent" (σ < 0.05) fit.

The core insight: NO method reaches "good" stress before k = 5 (SMACOF),
confirming GEO-LANG's high-dimensional character and justifying the v2.0
3-D research question.

Metaphor
--------
  "Like asking how many pages you need to summarise a book without losing
   meaning — 2 pages captures only a third of the story; you need 5+ to
   call it honest."

Caption (plain English)
-----------------------
  The curve shows how much information is lost when squashing 8 architectural
  dimensions down to k.  Every method stays in the "poor" zone until k = 5
  (SMACOF), and there is no sharp elbow — the space is genuinely high-
  dimensional.  The 2-D PCA plot we use for overview sits at stress = 0.53:
  well inside the red "poor" band.

Caption (technical)
-------------------
  Kruskal stress-1 vs projection dimensionality k = 1..7 for PCA, classical
  MDS (double-centering), and SMACOF.  SMACOF reaches "good" (σ < 0.10)
  only at k = 5 (σ = 0.075).  The absence of a clean elbow before k = 5
  indicates that the GEO-LANG pilot corpus spans a genuinely high-dimensional
  architectural space; a 2-D or 3-D visualisation is exploratory only.
  Stress thresholds follow Kruskal (1964).

Dependencies (dev-only)
-----------------------
    pip install matplotlib numpy
    (scipy needed only if recomputing from corpus)
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

_DEFAULT_CSV = _ROOT / "output" / "dimensionality" / "stress_curve.csv"


def _load_csv(path: Path):
    """Load stress_curve.csv → list of row dicts with float values."""
    rows = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            rows.append({k: (int(v) if k == "k" else float(v))
                         for k, v in row.items()})
    return rows


def _recompute(corpus_path: Path, max_k: int = 7):
    """Recompute via dimensionality_analysis.run_analysis (slow)."""
    scripts_dir = Path(__file__).parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from dimensionality_analysis import run_analysis
    from geolang.corpus import Corpus
    print(f"Loading corpus: {corpus_path}")
    corpus = Corpus.load(str(corpus_path))
    n = len(list(corpus.impl_ids))
    max_k = min(max_k, n - 1)
    print(f"Running stress-curve analysis (k=1..{max_k}) — this takes ~60 s ...")
    results, _, _, _ = run_analysis(corpus, max_k=max_k)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="GEO-LANG stress-vs-dimensionality elbow curve"
    )
    parser.add_argument("--csv", type=Path, default=None,
                        help=f"Load pre-computed stress_curve.csv "
                             f"(default: {_DEFAULT_CSV})")
    parser.add_argument("--corpus", type=Path,
                        default=_ROOT / "data" / "pilot_corpus.json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Save plot to this PNG path")
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()

    try:
        import matplotlib.pyplot as plt
        import matplotlib.patches as mpatches
        import numpy as np
    except ImportError as exc:
        sys.exit(f"Missing dependency: {exc}\nInstall with: pip install matplotlib numpy")

    # Load or recompute data
    csv_path = args.csv or _DEFAULT_CSV
    if csv_path.exists():
        print(f"Loading stress data from: {csv_path}")
        rows = _load_csv(csv_path)
    else:
        rows = _recompute(args.corpus)

    ks          = [r["k"] for r in rows]
    pca_stress  = [r["pca_stress"] for r in rows]
    cmds_stress = [r["cmds_stress"] for r in rows]
    smacof_s    = [r["smacof_stress"] for r in rows]
    pca_rho     = [r["pca_rho"] for r in rows]
    smacof_rho  = [r["smacof_rho"] for r in rows]

    # --- Figure: two panels (stress top, Spearman ρ bottom) ---
    fig, (ax_stress, ax_rho) = plt.subplots(
        2, 1, figsize=(9, 8), sharex=True,
        gridspec_kw={"height_ratios": [3, 1.6]},
    )

    # ── Stress panel ─────────────────────────────────────────────────────────
    ax = ax_stress

    # Threshold bands
    ax.axhspan(0.0,  0.05, color="#d1fae5", alpha=0.60, zorder=0)
    ax.axhspan(0.05, 0.10, color="#bbf7d0", alpha=0.40, zorder=0)
    ax.axhspan(0.10, 0.20, color="#fef9c3", alpha=0.60, zorder=0)
    ax.axhspan(0.20, 1.00, color="#fee2e2", alpha=0.40, zorder=0)

    # Threshold lines
    for y, label, col in [
        (0.05, "excellent  (σ < 0.05)", "#15803d"),
        (0.10, "good  (σ < 0.10)",      "#854d0e"),
        (0.20, "fair  (σ < 0.20)",      "#b45309"),
    ]:
        ax.axhline(y, color=col, linestyle="--", linewidth=1.0, alpha=0.7, zorder=1)
        ax.text(max(ks) + 0.08, y, label, va="center",
                fontsize=8, color=col, clip_on=False)

    # Method lines
    ax.plot(ks, pca_stress,  "o-", color="#e5a000", linewidth=1.8,
            markersize=6, label="PCA", zorder=3)
    ax.plot(ks, cmds_stress, "s-", color="#3b82d4", linewidth=1.8,
            markersize=6, label="Classical MDS", zorder=3)
    ax.plot(ks, smacof_s,    "^-", color="#2d8a4e", linewidth=2.2,
            markersize=7, label="SMACOF  (minimises stress directly)", zorder=4)

    # Annotate 2-D PCA point
    k2_idx = ks.index(2) if 2 in ks else None
    if k2_idx is not None:
        ax.annotate(
            f"2-D PCA used\nfor overview\n(σ = {pca_stress[k2_idx]:.3f})",
            xy=(2, pca_stress[k2_idx]),
            xytext=(2.4, pca_stress[k2_idx] + 0.08),
            fontsize=8, color="#e5a000",
            arrowprops=dict(arrowstyle="->", color="#e5a000", lw=0.9),
        )

    # Annotate first SMACOF "good" point
    for i, (k, s) in enumerate(zip(ks, smacof_s)):
        if s < 0.10:
            ax.annotate(
                f"First 'good' k\n(SMACOF σ = {s:.3f})",
                xy=(k, s),
                xytext=(k + 0.3, s + 0.06),
                fontsize=8, color="#2d8a4e",
                arrowprops=dict(arrowstyle="->", color="#2d8a4e", lw=0.9),
            )
            break

    ax.set_ylabel("Kruskal stress-1\n(lower = better fit)", fontsize=10)
    ax.set_ylim(0, max(pca_stress) * 1.12)
    ax.legend(fontsize=9, loc="upper right",
              framealpha=0.9, edgecolor="#e5e7eb")
    ax.set_title(
        "GEO-LANG — Stress vs Dimensionality\n"
        "No clean elbow before k = 5  ·  2-D projection is exploratory only",
        fontsize=11, pad=10,
    )
    ax.set_facecolor("#fafbfc")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle=":", color="#e5e7eb", linewidth=0.6, zorder=0)

    # ── Spearman ρ panel ──────────────────────────────────────────────────────
    ax2 = ax_rho
    ax2.plot(ks, pca_rho,   "o-", color="#e5a000", linewidth=1.6,
             markersize=5, label="PCA ρ")
    ax2.plot(ks, smacof_rho, "^-", color="#2d8a4e", linewidth=1.8,
             markersize=5, label="SMACOF ρ")
    ax2.axhline(0.80, color="#57606a", linestyle="--", linewidth=0.9,
                alpha=0.7, label="ρ = 0.80 (good rank preservation)")

    ax2.set_xlabel("Number of projection dimensions  k", fontsize=10)
    ax2.set_ylabel("Spearman ρ", fontsize=10)
    ax2.set_ylim(0.5, 1.02)
    ax2.set_xticks(ks)
    ax2.legend(fontsize=8.5, loc="lower right",
               framealpha=0.9, edgecolor="#e5e7eb")
    ax2.set_facecolor("#fafbfc")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.yaxis.grid(True, linestyle=":", color="#e5e7eb", linewidth=0.6, zorder=0)

    fig.tight_layout()

    if args.output:
        fig.savefig(args.output, dpi=150, bbox_inches="tight")
        print(f"Plot saved to: {args.output}")

    if not args.no_show:
        plt.show()
    else:
        plt.close()


if __name__ == "__main__":
    main()
