"""
tree_analysis.py — Is the GEO-LANG distance structure better described as a
tree than as a low-dimensional map?

Usage
-----
    cd GEO-LANG_v0_6
    pip install numpy scipy matplotlib          # analysis-only dependencies
    python scripts/tree_analysis.py [--corpus PATH] [--output-dir DIR]
                                    [--null-draws 30] [--coph-draws 2000] [--seed 0]

Why this script exists
----------------------
dimensionality_analysis.py reports a stress-vs-k curve for the pilot corpus but
has no baseline, so stress values cannot be told apart from what any matrix with
the same distance statistics would give.  This script adds:

  1. Distance concentration statistics (range, mean, CV).
  2. Eigenvalue spectrum of the double-centred matrix (Euclidean-embeddability).
  3. Free-parameter count per k:  n*k - k(k+1)/2  vs  n(n-1)/2 distances.
  4. SMACOF stress-1 for k = 1..max_k against two nulls matched to the observed
     mean and standard deviation of distances (shuffled distances; random
     metric point clouds).
  5. Cophenetic correlation of an average-linkage tree against random-metric
     and shuffled nulls, plus leave-one-out stability.
  6. Flat-cut sensitivity (cluster count and singletons across cut heights).
  7. A Newick tree (tree.nwk) and dendrogram.

Core GEO-LANG code keeps its "no third-party runtime dependencies" invariant;
this script is analysis-only and lives under scripts/.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

try:
    import numpy as np
    from scipy.cluster.hierarchy import cophenet, linkage, to_tree
    from scipy.spatial.distance import squareform
except ImportError as exc:  # pragma: no cover
    sys.exit(f"tree_analysis.py needs numpy and scipy ({exc}). "
             "Install with: pip install numpy scipy matplotlib")

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


# ---------------------------------------------------------------------------
# Distance matrix
# ---------------------------------------------------------------------------

def distance_matrix(corpus):
    """Return (ids, D) where D[i, j] = GEO-LANG architectural distance."""
    from geolang.compare import compare_all_pairs

    ids = list(corpus.impl_ids)
    n = len(ids)
    lookup = {}
    for r in compare_all_pairs(corpus):
        if r.score is not None:
            lookup[(r.impl_id_a, r.impl_id_b)] = r.score
            lookup[(r.impl_id_b, r.impl_id_a)] = r.score
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i != j:
                if (ids[i], ids[j]) not in lookup:
                    raise ValueError(f"No comparable dimensions for {ids[i]} / {ids[j]}")
                D[i, j] = lookup[(ids[i], ids[j])]
    return ids, D


# ---------------------------------------------------------------------------
# Embedding diagnostics
# ---------------------------------------------------------------------------

def spectrum(D):
    """Eigenvalues (descending) of the double-centred squared-distance matrix."""
    n = len(D)
    J = np.eye(n) - 1.0 / n
    return np.sort(np.linalg.eigvalsh(-0.5 * J @ (D ** 2) @ J))[::-1]


def free_params(n, k):
    """Coordinates minus rigid motions (k translations + k(k-1)/2 rotations)."""
    return n * k - k * (k + 1) // 2


def _pdist_full(X):
    return np.linalg.norm(X[:, None, :] - X[None, :, :], axis=-1)


def stress1(D, X):
    iu = np.triu_indices(len(D), 1)
    dp = _pdist_full(X)[iu]
    return float(np.sqrt(((D[iu] - dp) ** 2).sum() / (D[iu] ** 2).sum()))


def smacof(D, k, rng, n_init=8, max_iter=500, tol=1e-9):
    """Metric SMACOF (Guttman transform); returns (best_stress1, coords)."""
    n = len(D)
    inits = []
    # classical-MDS start, then random starts
    w, V = np.linalg.eigh(-0.5 * (np.eye(n) - 1.0 / n) @ (D ** 2) @ (np.eye(n) - 1.0 / n))
    idx = np.argsort(w)[::-1][:k]
    inits.append(V[:, idx] * np.sqrt(np.clip(w[idx], 1e-12, None)))
    for _ in range(n_init - 1):
        inits.append(rng.normal(size=(n, k)) * D.mean() / 2)
    best = (np.inf, None)
    for X in inits:
        prev = np.inf
        for _ in range(max_iter):
            dX = _pdist_full(X)
            with np.errstate(divide="ignore", invalid="ignore"):
                B = np.where(dX > 1e-12, -D / dX, 0.0)
            np.fill_diagonal(B, 0.0)
            np.fill_diagonal(B, -B.sum(axis=1))
            X = B @ X / n
            s = ((np.triu(D - _pdist_full(X), 1)) ** 2).sum()
            if prev - s < tol:
                break
            prev = s
        st = stress1(D, X)
        if st < best[0]:
            best = (st, X)
    return best


def _rescale_to(D, template):
    """Affinely match upper-triangle mean/sd of D to the template's."""
    n = len(D)
    iu = np.triu_indices(n, 1)
    v = D[iu]
    t = template[iu]
    v2 = (v - v.mean()) / v.std() * t.std() + t.mean()
    M = np.zeros((n, n))
    M[iu] = v2
    return M + M.T


def null_shuffled(D, rng):
    n = len(D)
    iu = np.triu_indices(n, 1)
    M = np.zeros((n, n))
    M[iu] = rng.permutation(D[iu])
    return M + M.T


def null_metric(D, rng, m):
    """Random m-D Gaussian point cloud, rescaled to D's mean and sd."""
    n = len(D)
    P = rng.normal(size=(n, m))
    return _rescale_to(_pdist_full(P), D)


def stress_curve(D, max_k, rng, null_draws):
    rows = []
    for k in range(1, max_k + 1):
        real, _ = smacof(D, k, rng, n_init=12)
        sh = np.mean([smacof(null_shuffled(D, rng), k, rng, n_init=3)[0] for _ in range(null_draws)])
        me = np.mean([smacof(null_metric(D, rng, 40), k, rng, n_init=3)[0] for _ in range(null_draws)])
        rows.append(dict(k=k, free_params=free_params(len(D), k),
                         n_distances=len(D) * (len(D) - 1) // 2,
                         real=real, null_shuffled=sh, null_metric40=me))
    return rows


# ---------------------------------------------------------------------------
# Tree diagnostics
# ---------------------------------------------------------------------------

def cophenetic_r(D, method="average"):
    v = squareform(D, checks=False)
    Z = linkage(v, method)
    return float(cophenet(Z, v)[0]), Z


def cophenetic_tests(D, rng, draws):
    real, Z = cophenetic_r(D)
    out = {"real": real}
    out["shuffled"] = np.array([cophenetic_r(null_shuffled(D, rng))[0] for _ in range(draws)])
    for m in (5, 10, 40):
        out[f"metric{m}"] = np.array([cophenetic_r(null_metric(D, rng, m))[0] for _ in range(draws)])
    return real, Z, out


def leave_one_out(D, ids):
    rows = []
    for i in range(len(ids)):
        keep = [j for j in range(len(ids)) if j != i]
        r, _ = cophenetic_r(D[np.ix_(keep, keep)])
        rows.append((ids[i], r))
    return rows


def cut_profile(Z, ids, cuts=(0.60, 0.65, 0.70, 0.73, 0.75, 0.78, 0.80, 0.85)):
    """Flat-cut sensitivity: cluster count, sizes and singleton count at each cut height."""
    from scipy.cluster.hierarchy import fcluster
    rows = []
    for h in cuts:
        lab = fcluster(Z, h, "distance")
        sizes = sorted((int(s) for s in np.bincount(lab)[1:]), reverse=True)
        members = [[ids[i] for i in range(len(ids)) if lab[i] == c] for c in sorted(set(lab))]
        rows.append(dict(cut=h, clusters=len(sizes), sizes=sizes,
                         singletons=sum(1 for s in sizes if s == 1), members=members))
    return rows


def to_newick(Z, ids):
    root = to_tree(Z)

    def rec(node, parent_h):
        if node.is_leaf():
            return f"{ids[node.id]}:{max(parent_h - 0.0, 0.0):.4f}"
        left = rec(node.left, node.dist)
        right = rec(node.right, node.dist)
        return f"({left},{right}):{max(parent_h - node.dist, 0.0):.4f}"

    return rec(root, root.dist) + ";"


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def write_outputs(out, ids, D, ev, curve, real, Z, coph, loo, plot=True):
    out.mkdir(parents=True, exist_ok=True)
    n = len(ids)
    iu = np.triu_indices(n, 1)
    v = D[iu]

    with open(out / "distances.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([""] + ids)
        for i, a in enumerate(ids):
            w.writerow([a] + [f"{D[i, j]:.6f}" for j in range(n)])
    with open(out / "stress_vs_null.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(curve[0].keys()))
        w.writeheader()
        for r in curve:
            w.writerow({k: (f"{x:.4f}" if isinstance(x, float) else x) for k, x in r.items()})
    (out / "tree.nwk").write_text(to_newick(Z, ids) + "\n")

    iso = sorted(zip(D.sum(1) / (n - 1), ids), reverse=True)
    pos = ev[ev > 1e-9].sum()
    neg = -ev[ev < -1e-9].sum()
    L = ["# GEO-LANG tree-vs-map diagnostics", "",
         f"Corpus: {n} implementations, {len(v)} pairwise distances. "
         "Generated by `scripts/tree_analysis.py`.", "",
         "## 1. Distance concentration", "",
         f"- range {v.min():.3f} – {v.max():.3f}, mean {v.mean():.3f}, sd {v.std():.3f}, "
         f"CV {v.std() / v.mean():.3f}",
         "- Most isolated (mean distance to rest): "
         + ", ".join(f"{b} {a:.3f}" for a, b in iso[:3]), "",
         "## 2. Eigenvalue spectrum (double-centred D²)", "",
         f"- share of variance, components 1–{min(9, n - 1)}: "
         + ", ".join(f"{x:.3f}" for x in (ev / ev.sum())[: n - 1]),
         f"- cumulative share, first 3: {(ev / ev.sum())[:3].sum():.3f}",
         f"- positive mass {pos:.3f}; negative mass {neg:.3f} "
         f"({'Euclidean-embeddable on this corpus' if neg < 1e-6 * max(pos, 1) else 'NON-Euclidean on this corpus'})", "",
         "## 3. SMACOF stress-1 vs null baselines", "",
         "Nulls are matched to the observed mean and sd of distances. "
         "`free_params = n*k - k(k+1)/2`; when it approaches the number of "
         "distances, low stress is expected from any matrix.", "",
         "| k | free params | distances | real | shuffled null | random-metric null (40-D) |",
         "|---|---|---|---|---|---|"]
    for r in curve:
        L.append(f"| {r['k']} | {r['free_params']} | {r['n_distances']} | {r['real']:.3f} | "
                 f"{r['null_shuffled']:.3f} | {r['null_metric40']:.3f} |")
    L += ["", "## 4. Tree structure (average linkage)", "",
          f"- cophenetic correlation, real: **{real:.3f}**", "",
          "| null | mean | 95th pct | p (null >= real) |", "|---|---|---|---|"]
    for key, label in [("shuffled", "shuffled distances (not a metric — easy to beat)"),
                       ("metric5", "random metric, 5-D points"),
                       ("metric10", "random metric, 10-D points"),
                       ("metric40", "random metric, 40-D points")]:
        a = coph[key]
        L.append(f"| {label} | {a.mean():.3f} | {np.percentile(a, 95):.3f} | {np.mean(a >= real):.4f} |")
    L += ["", "Leave-one-out cophenetic correlation (stability):", ""]
    L += [f"- without {name}: {r:.3f}" for name, r in loo]
    L += ["", "## 5. Flat-cut sensitivity (average linkage)", "",
          "| cut | clusters | sizes | singletons |", "|---|---|---|---|"]
    for r in cut_profile(Z, ids):
        L.append(f"| {r['cut']:.2f} | {r['clusters']} | {r['sizes']} | {r['singletons']} |")
    ref = [r for r in cut_profile(Z, ids, (0.73,))][0]
    L += ["", "Members at cut 0.73 (multi-member clusters; singletons listed last):", ""]
    multi = [m for m in ref["members"] if len(m) > 1]
    single = [m[0] for m in ref["members"] if len(m) == 1]
    L += [f"- {', '.join(m)}" for m in multi]
    if single:
        L.append(f"- singletons: {', '.join(single)}")
    L += ["", "Files: `distances.csv`, `stress_vs_null.csv`, `tree.nwk`"
          + (", `dendrogram.png`, `diagnostics.png`" if plot else "") + "."]
    (out / "results.md").write_text("\n".join(L) + "\n")

    if plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            from scipy.cluster.hierarchy import dendrogram
        except ImportError:
            print("matplotlib not installed — skipping plots")
            return
        fig, ax = plt.subplots(figsize=(8, 4))
        dendrogram(Z, labels=ids, ax=ax, color_threshold=0)
        ax.set_ylabel("architectural distance")
        ax.set_title("GEO-LANG pilot corpus — average-linkage tree")
        plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
        fig.tight_layout()
        fig.savefig(out / "dendrogram.png", dpi=140)
        plt.close(fig)

        fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
        ks = [r["k"] for r in curve]
        ax[0].plot(ks, [r["real"] for r in curve], "o-", lw=2, color="#c0392b", label="real (SMACOF)")
        ax[0].plot(ks, [r["null_shuffled"] for r in curve], "s--", color="#7f8c8d", label="null: shuffled")
        ax[0].plot(ks, [r["null_metric40"] for r in curve], "^--", color="#2980b9", label="null: random metric")
        ax[0].axhline(0.10, color="k", ls=":", lw=1)
        ax[0].set_xlabel("k"); ax[0].set_ylabel("Kruskal stress-1"); ax[0].legend(fontsize=8)
        ax[0].set_title("Stress vs. null baselines")
        ax[1].bar(range(1, len(ev) ), (ev / ev.sum())[: len(ev) - 1], color="#8e44ad")
        ax[1].set_title("Eigenvalue spectrum of D"); ax[1].set_xlabel("component")
        ax[2].hist(coph["metric10"], bins=40, color="#bdc3c7")
        ax[2].axvline(real, color="#c0392b", lw=2)
        ax[2].set_title(f"Cophenetic r = {real:.2f} vs random-metric null (10-D)")
        fig.tight_layout()
        fig.savefig(out / "diagnostics.png", dpi=140)
        plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corpus", type=Path, default=_ROOT / "data" / "pilot_corpus.json")
    ap.add_argument("--output-dir", type=Path, default=_ROOT / "output" / "tree_analysis")
    ap.add_argument("--max-k", type=int, default=7)
    ap.add_argument("--null-draws", type=int, default=30, help="random matrices per k for stress nulls")
    ap.add_argument("--coph-draws", type=int, default=2000, help="random matrices for cophenetic nulls")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-plots", action="store_true")
    args = ap.parse_args()

    from geolang.corpus import Corpus
    corpus = Corpus.load(str(args.corpus))
    ids, D = distance_matrix(corpus)
    rng = np.random.default_rng(args.seed)
    print(f"Corpus: {len(ids)} implementations")

    ev = spectrum(D)
    curve = stress_curve(D, min(args.max_k, len(ids) - 1), rng, args.null_draws)
    real, Z, coph = cophenetic_tests(D, rng, args.coph_draws)
    loo = leave_one_out(D, ids)
    write_outputs(args.output_dir, ids, D, ev, curve, real, Z, coph, loo, plot=not args.no_plots)
    print((args.output_dir / "results.md").read_text())


if __name__ == "__main__":
    main()
