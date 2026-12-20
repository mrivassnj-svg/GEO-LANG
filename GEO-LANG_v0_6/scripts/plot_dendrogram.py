"""
plot_dendrogram.py — Average-linkage hierarchical clustering dendrogram
                     for the GEO-LANG pilot corpus.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/plot_dendrogram.py [--corpus PATH] [--output PATH] [--no-show]
                                      [--cut-height FLOAT]

What it shows
-------------
Hierarchical clustering of the 10 pilot-corpus runtimes using average linkage
over GEO-LANG architectural distances.  Lower merge heights → closer
architectural similarity.

Cluster colour-coding (color_threshold = 0.73):
  #3b82d4 (blue)   — compiled / statically-typed  (gcc, rustc, ocaml, hotspot)
  #2d8a4e (green)  — dynamic / VM / scripting      (erlang_otp, cpython, luajit)
  #7c5cd8 (purple) — logic / proof / functional    (coq, ghc, swi_prolog)

A faint dashed horizontal line is drawn at the cut height so the reader
can immediately see which clusters would be produced at that threshold.

Plain-English caption
---------------------
  How similar are these 10 language runtimes?  Lower branches indicate closer
  architectural similarity: gcc and rustc pair up most closely, followed by
  ocaml and hotspot, while swi_prolog sits farthest apart from the rest of
  the corpus.

Technical caption
-----------------
  Average-linkage hierarchical clustering of the 10 runtimes in the GEO-LANG
  pilot corpus by architectural distance.  Compiled/statically-typed systems
  (gcc, rustc, ocaml, hotspot) form the tightest cluster (merging below 0.62),
  dynamic/VM languages (erlang_otp, cpython, luajit) cluster around 0.68, and
  swi_prolog branches off last above 0.90.

Dependencies (dev-only)
-----------------------
    pip install numpy matplotlib scipy
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


# ---------------------------------------------------------------------------
# Cluster colour palette — maps leaf label → hex colour for the three groups
# ---------------------------------------------------------------------------

_CLUSTER_COLORS = {
    # Compiled / statically-typed
    "gcc":         "#3b82d4",
    "rustc":       "#3b82d4",
    "ocaml":       "#3b82d4",
    "hotspot":     "#3b82d4",
    # Dynamic / VM / scripting
    "erlang_otp":  "#2d8a4e",
    "cpython":     "#2d8a4e",
    "luajit":      "#2d8a4e",
    # Logic / proof / functional
    "coq":         "#7c5cd8",
    "ghc":         "#7c5cd8",
    "swi_prolog":  "#7c5cd8",
}

_LEGEND_PATCHES = [
    ("#3b82d4", "Compiled / statically typed  (gcc, rustc, ocaml, hotspot)"),
    ("#2d8a4e", "Dynamic / VM / scripting  (erlang_otp, cpython, luajit)"),
    ("#7c5cd8", "Logic / proof / functional  (coq, ghc, swi_prolog)"),
]


def _build_distance_matrix(corpus):
    """Return (ids, condensed_distance_array) suitable for scipy linkage."""
    from geolang.compare import compare_all_pairs

    ids = sorted(corpus.impl_ids)
    n = len(ids)
    idx = {iid: i for i, iid in enumerate(ids)}

    pairs = compare_all_pairs(corpus)
    dist = [[0.0] * n for _ in range(n)]
    for r in pairs:
        if r.score is None:
            continue
        i = idx.get(r.impl_id_a)
        j = idx.get(r.impl_id_b)
        if i is None or j is None:
            continue
        dist[i][j] = r.score
        dist[j][i] = r.score

    # Condensed upper-triangle for scipy
    condensed = []
    for i in range(n):
        for j in range(i + 1, n):
            condensed.append(dist[i][j])

    return ids, condensed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="GEO-LANG average-linkage hierarchical clustering dendrogram"
    )
    parser.add_argument(
        "--corpus", type=Path,
        default=_ROOT / "data" / "pilot_corpus.json",
    )
    parser.add_argument(
        "--output", type=Path, default=None,
        help="Save plot to this PNG path",
    )
    parser.add_argument(
        "--no-show", action="store_true",
        help="Do not open an interactive window",
    )
    parser.add_argument(
        "--cut-height", type=float, default=0.73,
        help="Draw a dashed horizontal cut line at this distance (default 0.73)",
    )
    args = parser.parse_args()

    try:
        import matplotlib.pyplot as plt
        import matplotlib.patches as mpatches
        import numpy as np
        from scipy.cluster.hierarchy import linkage, dendrogram
    except ImportError as exc:
        sys.exit(
            f"Missing dependency: {exc}\n"
            "Install with: pip install matplotlib scipy numpy"
        )

    from geolang.corpus import Corpus

    print(f"Loading corpus: {args.corpus}")
    corpus = Corpus.load(str(args.corpus))
    ids, condensed = _build_distance_matrix(corpus)
    n = len(ids)
    print(f"  {n} implementations, {len(condensed)} pairs")

    # Average-linkage clustering
    Z = linkage(condensed, method="average")

    # Build the per-leaf colour list in the order scipy will draw them
    # We pass link_color_func to colour entire branches by their majority group.
    # Simpler: use leaf_colors by assigning each label a colour, then override
    # the link colours via link_color_func based on the leaves below each node.

    # Map cluster → colour for scipy's color_threshold mechanism
    # We provide a custom link_color_func that walks the linkage tree.
    leaf_colors = [_CLUSTER_COLORS.get(iid, "#57606a") for iid in ids]

    def _link_color_func(node_id):
        """Return hex colour for the branch ending at node_id."""
        # scipy node IDs: 0..n-1 are leaves; n..2n-2 are internal nodes.
        # We climb the linkage tree to collect all leaves below this node.
        def _leaves(nid):
            if nid < n:
                return {nid}
            row = Z[nid - n]
            left, right = int(row[0]), int(row[1])
            return _leaves(left) | _leaves(right)

        below = _leaves(node_id)
        colors = {_CLUSTER_COLORS.get(ids[li], "#57606a") for li in below}
        if len(colors) == 1:
            return colors.pop()
        return "#adb5bd"  # mixed — neutral grey

    # Draw dendrogram
    fig, ax = plt.subplots(figsize=(11, 6))

    ddata = dendrogram(
        Z,
        labels=ids,
        orientation="top",
        above_threshold_color="#adb5bd",
        color_threshold=args.cut_height,
        link_color_func=_link_color_func,
        ax=ax,
    )

    # Colour the x-axis leaf labels to match their cluster
    for lbl in ax.get_xticklabels():
        name = lbl.get_text()
        lbl.set_color(_CLUSTER_COLORS.get(name, "#1f2328"))
        lbl.set_fontsize(10)

    # --- Cut-height dashed line ---
    ax.axhline(
        y=args.cut_height,
        color="#57606a",
        linestyle="--",
        linewidth=1.0,
        alpha=0.7,
        zorder=0,
        label=f"Cut height = {args.cut_height:.2f}",
    )
    ax.text(
        0.99, args.cut_height,
        f"cut = {args.cut_height:.2f}",
        transform=ax.get_yaxis_transform(),
        va="bottom",
        ha="right",
        fontsize=8,
        color="#57606a",
    )

    # --- Axes labels & title ---
    ax.set_ylabel(
        "Architectural distance  (lower = more similar)",
        fontsize=10,
        labelpad=8,
    )
    ax.set_xlabel(
        "Runtime implementation",
        fontsize=10,
        labelpad=8,
    )
    ax.set_title(
        "GEO-LANG Pilot Corpus — Average-Linkage Hierarchical Clustering",
        fontsize=12,
        pad=12,
    )

    # --- Cluster colour legend ---
    patches = [
        mpatches.Patch(facecolor=col, label=label, linewidth=0)
        for col, label in _LEGEND_PATCHES
    ]
    ax.legend(
        handles=patches,
        loc="upper left",
        fontsize=8.5,
        framealpha=0.9,
        edgecolor="#e5e7eb",
    )

    ax.set_facecolor("#fafbfc")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle=":", color="#e5e7eb", linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)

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
