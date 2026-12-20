"""
plot_pca.py — 2-D PCA projection of the GEO-LANG pilot corpus.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/plot_pca.py [--corpus PATH] [--output PATH] [--no-show]

Dependencies (dev-only)
-----------------------
    pip install numpy matplotlib

What it does
------------
1. Encodes all corpus implementations as fixed-length feature vectors using
   the global shared vocabulary (all corpus terms unioned per dimension).
2. Drops zero-variance columns.
3. Centers and scales the matrix (z-score per column, skipping zero-std cols).
4. Runs PCA (SVD) to find the 2 principal components.
5. Plots the resulting 2-D scatter with impl labels.

The 2-D projection is a sanity check: implementations that are architecturally
similar (small GEO-LANG distance) should cluster together.  The plot makes the
geometric claim visually inspectable without requiring a formal proof.

Output
------
- Shows the plot in a window (unless --no-show is passed).
- Saves a PNG if --output is given.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


# ---------------------------------------------------------------------------
# Pure-Python PCA (no numpy required for the core logic)
# ---------------------------------------------------------------------------

def _mean(col: List[float]) -> float:
    return sum(col) / len(col) if col else 0.0


def _std(col: List[float], mu: float) -> float:
    n = len(col)
    if n < 2:
        return 0.0
    return math.sqrt(sum((x - mu) ** 2 for x in col) / (n - 1))


def _center_scale(matrix: List[List[float]]) -> Tuple[List[List[float]], List[int]]:
    """
    Z-score normalise each column; return normalised matrix and kept column indices.
    Columns with zero std are dropped (they carry no variance).
    """
    n_rows = len(matrix)
    n_cols = len(matrix[0]) if matrix else 0
    kept: List[int] = []
    normed: List[List[float]] = [[] for _ in range(n_rows)]

    for c in range(n_cols):
        col = [matrix[r][c] for r in range(n_rows)]
        mu = _mean(col)
        sigma = _std(col, mu)
        if sigma < 1e-12:
            continue
        kept.append(c)
        for r in range(n_rows):
            normed[r].append((col[r] - mu) / sigma)

    return normed, kept


def _matmul(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    """Plain matrix multiplication."""
    n, m = len(A), len(A[0])
    p = len(B[0])
    C = [[0.0] * p for _ in range(n)]
    for i in range(n):
        for k in range(m):
            if A[i][k] == 0.0:
                continue
            for j in range(p):
                C[i][j] += A[i][k] * B[k][j]
    return C


def _transpose(A: List[List[float]]) -> List[List[float]]:
    n, m = len(A), len(A[0])
    return [[A[i][j] for i in range(n)] for j in range(m)]


def _power_iteration_top2(
    cov: List[List[float]],
    n_iter: int = 200,
) -> Tuple[List[float], List[float]]:
    """
    Extract the top-2 eigenvectors of a symmetric matrix using power iteration.

    Returns (pc1, pc2) each as a list of floats.
    """
    d = len(cov)

    def _normalise(v: List[float]) -> List[float]:
        mag = math.sqrt(sum(x * x for x in v))
        if mag < 1e-14:
            return v
        return [x / mag for x in v]

    def _matvec(M: List[List[float]], v: List[float]) -> List[float]:
        return [sum(M[i][j] * v[j] for j in range(d)) for i in range(d)]

    def _deflate(M: List[List[float]], v: List[float]) -> List[List[float]]:
        """M - (M v vT) deflation."""
        Mv = _matvec(M, v)
        lam = sum(v[i] * Mv[i] for i in range(d))
        return [[M[i][j] - lam * v[i] * v[j] for j in range(d)] for i in range(d)]

    # PC1
    import random
    rng = random.Random(42)
    v1 = _normalise([rng.gauss(0, 1) for _ in range(d)])
    for _ in range(n_iter):
        v1 = _normalise(_matvec(cov, v1))

    # Deflate and compute PC2
    cov2 = _deflate(cov, v1)
    v2 = _normalise([rng.gauss(0, 1) for _ in range(d)])
    for _ in range(n_iter):
        v2 = _normalise(_matvec(cov2, v2))

    return v1, v2


def pca_2d(matrix: List[List[float]]) -> List[Tuple[float, float]]:
    """
    Project a data matrix (n_samples × n_features) onto the top 2 PCs.

    Returns [(x, y), ...] in PC1/PC2 space.
    """
    normed, _ = _center_scale(matrix)
    if not normed or not normed[0]:
        return [(0.0, 0.0)] * len(matrix)

    n = len(normed)
    m = len(normed[0])

    # Covariance matrix (m × m) = X^T X / (n-1)
    XT = _transpose(normed)
    cov = [[0.0] * m for _ in range(m)]
    for i in range(m):
        for j in range(i, m):
            v = sum(XT[i][k] * XT[j][k] for k in range(n)) / max(n - 1, 1)
            cov[i][j] = v
            cov[j][i] = v

    pc1, pc2 = _power_iteration_top2(cov)

    # Project each sample
    coords: List[Tuple[float, float]] = []
    for row in normed:
        x = sum(row[j] * pc1[j] for j in range(m))
        y = sum(row[j] * pc2[j] for j in range(m))
        coords.append((x, y))
    return coords


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    try:
        import matplotlib
        import matplotlib.pyplot as plt
        import numpy as np
        HAS_NUMPY = True
    except ImportError:
        HAS_NUMPY = False

    parser = argparse.ArgumentParser(
        description="2-D PCA projection of the GEO-LANG corpus"
    )
    parser.add_argument("--corpus", type=Path, default=_ROOT / "data" / "pilot_corpus.json")
    parser.add_argument("--output", type=Path, default=None,
                        help="Save plot to this PNG path")
    parser.add_argument("--no-show", action="store_true",
                        help="Do not open an interactive window")
    args = parser.parse_args()

    from geolang.corpus import Corpus
    from geolang.embed import encode_record
    from geolang.taxonomy import get_vocabulary_for_dimension
    from geolang.model import DIMENSIONS

    print(f"Loading corpus: {args.corpus}")
    corpus = Corpus.load(str(args.corpus))
    ids = list(corpus.impl_ids)
    print(f"  {len(ids)} implementations")

    # Build shared vocabularies from the global taxonomy so all records are
    # comparable in the same coordinate space.
    shared_vocabs = {
        dim_id: get_vocabulary_for_dimension(dim_id)
        for dim_id in DIMENSIONS
    }

    print("Encoding records ...")
    encoded = [encode_record(corpus[iid], vocabularies=shared_vocabs) for iid in ids]
    vectors = [e.vector for e in encoded]

    if HAS_NUMPY:
        # Use numpy for speed and matplotlib for plotting.
        X = np.array(vectors, dtype=float)
        # Drop zero-variance columns
        std = X.std(axis=0)
        X = X[:, std > 1e-12]
        # Z-score
        X = (X - X.mean(axis=0)) / np.where(X.std(axis=0) > 1e-12, X.std(axis=0), 1.0)
        # SVD-based PCA
        U, S, Vt = np.linalg.svd(X, full_matrices=False)
        coords = [(float(U[i, 0] * S[0]), float(U[i, 1] * S[1])) for i in range(len(ids))]
        pct_var = S[:2] ** 2 / (S ** 2).sum() * 100
        xlabel = f"PC1 ({pct_var[0]:.1f}% var)"
        ylabel = f"PC2 ({pct_var[1]:.1f}% var)"
    else:
        print("  numpy not found — using pure-Python PCA (slower, no variance explained)")
        coords = pca_2d(vectors)
        xlabel = "PC1"
        ylabel = "PC2"

    print("Computing pairwise distances for edge colouring ...")
    from geolang.compare import compare_all_pairs
    pairs = compare_all_pairs(corpus)
    dist_map = {
        (min(r.impl_id_a, r.impl_id_b), max(r.impl_id_a, r.impl_id_b)): r.score
        for r in pairs if r.score is not None
    }
    id_set = set(ids)

    if not HAS_NUMPY:
        try:
            import matplotlib
            import matplotlib.pyplot as plt
        except ImportError:
            print("matplotlib not installed. Install with: pip install matplotlib")
            print("\nPC coordinates (no plot):")
            for iid, (x, y) in zip(ids, coords):
                print(f"  {iid:<18} PC1={x:+.4f}  PC2={y:+.4f}")
            return

    # --- Plotting ---
    fig, ax = plt.subplots(figsize=(9, 7))
    fig.suptitle("GEO-LANG Pilot Corpus — 2-D PCA Projection", fontsize=13, y=0.97)

    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]

    # Draw edges coloured by architectural distance
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            key = (min(ids[i], ids[j]), max(ids[i], ids[j]))
            d = dist_map.get(key)
            if d is None:
                continue
            # Green (similar) → Red (distant)
            r = min(1.0, d * 2)
            g = min(1.0, (1.0 - d) * 2)
            ax.plot([xs[i], xs[j]], [ys[i], ys[j]],
                    color=(r, g, 0.1), alpha=0.25, linewidth=0.7, zorder=1)

    # Base scatter — all points
    ax.scatter(xs, ys, s=90, color="#3b82d4", zorder=3, edgecolors="#1e3a5f", linewidths=0.6)

    # GHC outlier ring — most systematically misplaced implementation in 2-D
    # True distance from ocaml = 0.756; projected distance = 0.017 (error 0.739)
    if "ghc" in ids:
        ghc_idx = ids.index("ghc")
        ax.scatter(
            [xs[ghc_idx]], [ys[ghc_idx]],
            s=320, facecolors="none", edgecolors="#dc2626",
            linewidths=2.0, zorder=4,
        )
        ax.annotate(
            "GHC misplaced in 2-D\n"
            "true d(ghc, ocaml) = 0.756\n"
            "projected = 0.017  (Δ = 0.739)",
            xy=(xs[ghc_idx], ys[ghc_idx]),
            xytext=(xs[ghc_idx] + (max(xs) - min(xs)) * 0.18,
                    ys[ghc_idx] - (max(ys) - min(ys)) * 0.14),
            fontsize=7.5,
            color="#dc2626",
            arrowprops=dict(arrowstyle="->", color="#dc2626", lw=1.0),
            bbox=dict(boxstyle="round,pad=0.3", facecolor="#fff5f5",
                      edgecolor="#dc2626", alpha=0.85),
            zorder=5,
        )

    for iid, x, y in zip(ids, xs, ys):
        ax.annotate(
            iid,
            (x, y),
            textcoords="offset points",
            xytext=(6, 4),
            fontsize=8.5,
            color="#1f2328",
        )

    ax.set_xlabel(xlabel, fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.axhline(0, color="#e5e7eb", linewidth=0.5, zorder=0)
    ax.axvline(0, color="#e5e7eb", linewidth=0.5, zorder=0)
    ax.set_facecolor("#fafbfc")
    fig.tight_layout()

    if args.output:
        fig.savefig(args.output, dpi=150, bbox_inches="tight")
        print(f"Plot saved to: {args.output}")

    if not args.no_show:
        plt.show()
    else:
        plt.close()

    print("\nPC coordinates:")
    for iid, (x, y) in zip(ids, coords):
        print(f"  {iid:<18} PC1={x:+.4f}  PC2={y:+.4f}")


if __name__ == "__main__":
    main()
