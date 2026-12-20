"""
plot_distance_matrix.py — 10×10 pairwise architectural-distance heatmap.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/plot_distance_matrix.py [--corpus PATH] [--output PATH] [--no-show]

What it shows
-------------
All 45 pairwise GEO-LANG architectural distances rendered as a symmetric
colour grid.  Implementations are sorted by cluster so the cold blue block
in the top-left (compiled/statically-typed: gcc, rustc, ocaml, hotspot) and
the warm red border of swi_prolog / coq stand out immediately.

Metaphor
--------
  "A heat map of city distances — the cold blue block is the compiled
   cluster, the hot red border shows swi_prolog pushing everyone away."

Colour scale
------------
  Cool blue (#dbeafe → #1e3a5f)  =  architecturally similar (low distance)
  Warm red  (#fee2e2 → #7f1d1d)  =  architecturally distant (high distance)
  Diagonal  = white (self-distance = 0)

Cluster row/column order
------------------------
  Compiled/static : gcc, rustc, ocaml, hotspot
  Dynamic/VM      : erlang_otp, cpython, luajit
  Logic/proof/func: coq, ghc, swi_prolog

Caption (plain English)
-----------------------
  Every cell shows how architecturally different two runtimes are.
  Blue = similar, red = distant.  The cool block in the top-left confirms
  that gcc, rustc, OCaml, and HotSpot form the tightest cluster.
  SWI-Prolog's blazing-red column shows it is the most isolated runtime
  in the corpus.

Caption (technical)
-------------------
  Symmetric 10×10 distance matrix of GEO-LANG architectural distances.
  Implementations are sorted by qualitative cluster.  The compiled/statically-
  typed group (gcc, rustc, ocaml, hotspot) produces the smallest intra-cluster
  distances (0.56–0.67); swi_prolog records the highest distances against all
  other implementations (0.86–0.95).

Dependencies (dev-only)
-----------------------
    pip install numpy matplotlib
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# Canonical display order: cluster-sorted
_ORDER = [
    "gcc", "rustc", "ocaml", "hotspot",       # compiled / statically typed
    "erlang_otp", "cpython", "luajit",          # dynamic / VM / scripting
    "coq", "ghc", "swi_prolog",                 # logic / proof / functional
]

_CLUSTER_LINES = [4, 7]   # draw dividers after index 3 and 6

_DISPLAY_NAMES = {
    "gcc": "gcc",
    "rustc": "rustc",
    "ocaml": "ocaml",
    "hotspot": "hotspot",
    "erlang_otp": "erlang/otp",
    "cpython": "cpython",
    "luajit": "luajit",
    "coq": "coq",
    "ghc": "ghc",
    "swi_prolog": "swi-prolog",
}


def _build_matrix(corpus):
    from geolang.compare import compare_all_pairs
    pairs = compare_all_pairs(corpus)
    dist = {}
    for r in pairs:
        if r.score is not None:
            dist[(r.impl_id_a, r.impl_id_b)] = r.score
            dist[(r.impl_id_b, r.impl_id_a)] = r.score

    ids = [iid for iid in _ORDER if iid in {iid for iid, _ in dist} | {iid for _, iid in dist}]
    # fall back to whatever is in corpus if ORDER doesn't match
    all_ids = list(corpus.impl_ids)
    ids = [iid for iid in _ORDER if iid in all_ids] + \
          [iid for iid in all_ids if iid not in _ORDER]

    n = len(ids)
    mat = [[0.0] * n for _ in range(n)]
    for i, a in enumerate(ids):
        for j, b in enumerate(ids):
            if i != j:
                mat[i][j] = dist.get((a, b), 1.0)
    return ids, mat


def main() -> None:
    parser = argparse.ArgumentParser(
        description="GEO-LANG pairwise architectural-distance heatmap"
    )
    parser.add_argument("--corpus", type=Path,
                        default=_ROOT / "data" / "pilot_corpus.json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Save plot to this PNG path")
    parser.add_argument("--no-show", action="store_true")
    args = parser.parse_args()

    try:
        import matplotlib.pyplot as plt
        import matplotlib.colors as mcolors
        import numpy as np
    except ImportError as exc:
        sys.exit(f"Missing dependency: {exc}\nInstall with: pip install matplotlib numpy")

    from geolang.corpus import Corpus

    print(f"Loading corpus: {args.corpus}")
    corpus = Corpus.load(str(args.corpus))
    ids, mat = _build_matrix(corpus)
    n = len(ids)
    labels = [_DISPLAY_NAMES.get(iid, iid) for iid in ids]

    Z = np.array(mat)

    # Custom diverging colormap: white at 0, blue for similar, red for distant
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "geo_heatmap",
        ["#dbeafe", "#93c5fd", "#3b82f6", "#1e3a5f",   # blue side (low)
         "#7f1d1d", "#dc2626", "#fca5a5", "#fee2e2"],   # red side (high)
        N=256,
    )
    # Actually: low = blue, high = red — reverse so blue = small distances
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "geo_heatmap",
        ["#dbeafe", "#bfdbfe", "#60a5fa", "#2563eb", "#1e3a5f",
         "#7f1d1d", "#b91c1c", "#ef4444", "#fca5a5", "#fee2e2"],
        N=512,
    )

    fig, ax = plt.subplots(figsize=(9, 8))
    im = ax.imshow(Z, cmap=cmap, vmin=0.0, vmax=1.0, aspect="equal")

    # Colour bar
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label("Architectural distance  (0 = identical, 1 = maximally different)",
                   fontsize=9)

    # Tick labels
    ax.set_xticks(range(n))
    ax.set_yticks(range(n))
    ax.set_xticklabels(labels, rotation=40, ha="right", fontsize=9)
    ax.set_yticklabels(labels, fontsize=9)

    # Annotate each cell with the distance value
    for i in range(n):
        for j in range(n):
            val = Z[i, j]
            text_color = "white" if val > 0.75 or (val > 0.40 and val < 0.60) else "#1f2328"
            if i == j:
                ax.text(j, i, "—", ha="center", va="center",
                        fontsize=7.5, color="#57606a")
            else:
                ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                        fontsize=7, color=text_color)

    # Cluster divider lines
    for idx in _CLUSTER_LINES:
        if idx < n:
            ax.axhline(idx - 0.5, color="white", linewidth=2.0)
            ax.axvline(idx - 0.5, color="white", linewidth=2.0)

    ax.set_title(
        "GEO-LANG Pilot Corpus — Pairwise Architectural Distance Matrix\n"
        "Blue = similar  ·  Red = distant  ·  White lines = cluster boundaries",
        fontsize=11, pad=12,
    )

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
