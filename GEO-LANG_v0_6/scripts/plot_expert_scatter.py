"""
plot_expert_scatter.py — Expert judgment vs GEO-LANG distance scatter.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/plot_expert_scatter.py [--corpus PATH] [--output PATH] [--no-show]
                                          [--judgments PATH]

What it shows
-------------
Each dot is one of the 15 pilot pairs.  X-axis = expert distance (derived
from published paradigm taxonomy similarity scores).  Y-axis = GEO-LANG
computed distance.  The diagonal = perfect agreement.

Dots near the diagonal → GEO-LANG agrees with the expert taxonomy.
Dots far from it → interesting disagreements worth investigating.

IMPORTANT — CIRCULAR-REASONING CAVEAT
--------------------------------------
The built-in pilot judgment set (15 pairs) was assigned by the GEO-LANG
research lead using published taxonomies (van Roy & Haridi 2004; Nanz &
Furia 2015).  It is NOT independent expert validation.  The correlation
this plot shows is an internal sanity-check, not evidence of external
validity.  See expert_validation.py for the full independent-validation
protocol (Phase VII).

This caveat is printed in the plot subtitle.

Metaphor
--------
  "Does the machine agree with the expert?  Each dot is a pair — dots near
   the diagonal say yes, dots far from it are open questions."

Caption (plain English)
-----------------------
  Each dot is a pair of runtimes.  The x-position shows what a human expert
  would say about their similarity (from published language-family taxonomy);
  the y-position shows what GEO-LANG computes.  Dots near the diagonal mean
  the two agree.  The gcc/rustc dot sits close to the diagonal (both say
  "very similar"); the ghc/gcc dot is far from it — GEO-LANG scores them
  as more different than the expert taxonomy suggests.

Caption (technical)
-------------------
  Scatter of expert-derived distance (x, from van Roy & Haridi 2004 pilot
  judgments, converted: d = 1 − sim/10) against GEO-LANG pairwise distance
  (y) for 15 selected pairs.  Spearman ρ is shown in the legend.
  NOTE: pilot judgments are not independent — see module docstring.

Dependencies (dev-only)
-----------------------
    pip install matplotlib numpy
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def _spearman(xs, ys):
    n = len(xs)
    if n < 2:
        return float("nan")

    def _ranks(vals):
        indexed = sorted(range(n), key=lambda i: vals[i])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j < n - 1 and vals[indexed[j]] == vals[indexed[j + 1]]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[indexed[k]] = avg
            i = j + 1
        return ranks

    rx, ry = _ranks(xs), _ranks(ys)
    d2 = sum((rx[i] - ry[i]) ** 2 for i in range(n))
    return 1.0 - 6.0 * d2 / (n * (n * n - 1))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="GEO-LANG expert judgment vs computed distance scatter"
    )
    parser.add_argument("--corpus", type=Path,
                        default=_ROOT / "data" / "pilot_corpus.json")
    parser.add_argument("--judgments", type=Path, default=None,
                        help="External judgment JSON (default: built-in pilot set)")
    parser.add_argument("--output", type=Path, default=None,
                        help="Save plot to this PNG path")
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()

    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError as exc:
        sys.exit(f"Missing dependency: {exc}\nInstall with: pip install matplotlib numpy")

    # Load judgments
    scripts_dir = Path(__file__).parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))

    if args.judgments:
        judgments = json.loads(args.judgments.read_text())
    else:
        from expert_validation import PILOT_JUDGMENTS
        judgments = PILOT_JUDGMENTS
        print("Using built-in pilot judgment set.")
        print("WARNING: NOT independent validation — internal sanity-check only.")

    from geolang.corpus import Corpus
    from geolang.compare import compare
    from expert_validation import run_comparison

    print(f"Loading corpus: {args.corpus}")
    corpus = Corpus.load(str(args.corpus))
    result = run_comparison(corpus, judgments)

    expert_dists = result["expert_dists"]
    geolang_dists = result["geolang_dists"]
    matched = result["matched"]
    rho = result["spearman_rho"]

    # Annotate specific interesting pairs
    # near-diagonal = agreement, far-from-diagonal = disagreement
    deviations = [
        (abs(expert_dists[i] - geolang_dists[i]), matched[i])
        for i in range(len(matched))
    ]
    deviations.sort(reverse=True)
    top_outliers = {f"{a}/{b}" for _, (a, b, *_) in deviations[:4]}
    # Also label tight-agreement anchors
    deviations_asc = sorted(deviations)
    top_agreements = {f"{a}/{b}" for _, (a, b, *_) in deviations_asc[:2]}
    highlight_pairs = top_outliers | top_agreements

    # Colour: how far from diagonal
    max_dev = max(abs(ed - gd) for ed, gd in zip(expert_dists, geolang_dists))

    # --- Plot ---
    fig, ax = plt.subplots(figsize=(8, 7))

    # Diagonal
    ax.plot([0, 1], [0, 1], color="#e5e7eb", linewidth=1.4,
            linestyle="-", zorder=1, label="Perfect agreement (diagonal)")

    # ±0.15 tolerance band
    ax.fill_between([0, 1], [0 - 0.15, 1 - 0.15], [0 + 0.15, 1 + 0.15],
                    color="#dbeafe", alpha=0.30, zorder=0,
                    label="±0.15 tolerance band")

    # Scatter
    for i, (a, b, esim, gd, cov, notes) in enumerate(matched):
        ed = expert_dists[i]
        dev = abs(ed - gd)
        pair_key = f"{a}/{b}"

        # colour by deviation: blue = good, orange = moderate, red = outlier
        if dev < 0.10:
            dot_color = "#2d8a4e"
        elif dev < 0.20:
            dot_color = "#e5a000"
        else:
            dot_color = "#dc2626"

        ax.scatter(ed, gd, s=70, color=dot_color,
                   edgecolors="#1f2328", linewidths=0.5, zorder=3)

        if pair_key in highlight_pairs:
            label = f"{a}/{b}"
            # offset label to avoid overlap
            x_off = 0.015 if ed < 0.5 else -0.015
            y_off = 0.018
            ha = "left" if ed < 0.5 else "right"
            ax.annotate(
                label,
                xy=(ed, gd),
                xytext=(ed + x_off, gd + y_off),
                fontsize=8,
                color="#1f2328",
                arrowprops=dict(arrowstyle="-", color="#adb5bd", lw=0.7),
            )

    # Legend patches
    import matplotlib.patches as mpatches
    patches = [
        mpatches.Patch(color="#2d8a4e", label="Deviation < 0.10  (good agreement)"),
        mpatches.Patch(color="#e5a000", label="Deviation 0.10–0.20  (moderate)"),
        mpatches.Patch(color="#dc2626", label="Deviation > 0.20  (outlier)"),
    ]
    handles, lhands = ax.get_legend_handles_labels()
    ax.legend(
        handles=handles + patches,
        fontsize=8.5,
        loc="upper left",
        framealpha=0.9,
        edgecolor="#e5e7eb",
    )

    ax.set_xlabel(
        "Expert distance  (1 − expert similarity / 10)\n"
        "Source: van Roy & Haridi 2004 pilot  —  NOT independent validation",
        fontsize=10,
    )
    ax.set_ylabel("GEO-LANG architectural distance", fontsize=10)
    ax.set_xlim(-0.02, 1.05)
    ax.set_ylim(-0.02, 1.05)

    ax.set_title(
        f"Expert Judgment vs GEO-LANG Distance  —  Spearman ρ = {rho:.3f}\n"
        "⚠  Pilot judgments are NOT independent — internal sanity-check only",
        fontsize=11, pad=10,
    )

    ax.set_facecolor("#fafbfc")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle=":", color="#e5e7eb", linewidth=0.6, zorder=0)
    ax.xaxis.grid(True, linestyle=":", color="#e5e7eb", linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)

    fig.tight_layout()

    if args.output:
        fig.savefig(args.output, dpi=150, bbox_inches="tight")
        print(f"Plot saved to: {args.output}")

    if not args.no_show:
        plt.show()
    else:
        plt.close()

    print(f"\nSpearman ρ = {rho:.4f} ({len(matched)} pairs)")
    print("\nTop disagreements (GEO-LANG vs expert):")
    for dev, (a, b, esim, gd, cov, notes) in deviations[:5]:
        ed = 1.0 - esim / 10.0
        print(f"  {a}/{b:<30}  expert_d={ed:.3f}  geo_d={gd:.3f}  Δ={dev:+.3f}")


if __name__ == "__main__":
    main()
