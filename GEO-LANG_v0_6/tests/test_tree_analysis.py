"""Smoke tests for scripts/tree_analysis.py (analysis-only; skipped without numpy/scipy)."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("scipy")

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import tree_analysis as ta  # noqa: E402


def _points_matrix(n=8, k=2, seed=0):
    P = np.random.default_rng(seed).normal(size=(n, k))
    return ta._pdist_full(P)


def test_free_params_formula():
    assert ta.free_params(10, 5) == 35
    assert ta.free_params(10, 7) == 42
    assert ta.free_params(10, 1) == 9


def test_euclidean_points_have_no_negative_eigenvalues():
    ev = ta.spectrum(_points_matrix())
    assert ev.min() > -1e-9


def test_smacof_recovers_exact_planar_configuration():
    D = _points_matrix(k=2)
    stress, _ = ta.smacof(D, 2, np.random.default_rng(0))
    assert stress < 1e-3


def test_cophenetic_is_one_for_ultrametric():
    # ultrametric: {a,b} merge at 1, {c,d} at 1, all four at 2
    D = np.array([[0, 1, 2, 2], [1, 0, 2, 2], [2, 2, 0, 1], [2, 2, 1, 0]], float)
    r, _ = ta.cophenetic_r(D)
    assert r == pytest.approx(1.0)


def test_nulls_match_mean_and_sd():
    D = _points_matrix(n=10, k=3)
    iu = np.triu_indices(10, 1)
    rng = np.random.default_rng(1)
    for M in (ta.null_shuffled(D, rng), ta.null_metric(D, rng, 20)):
        assert M[iu].mean() == pytest.approx(D[iu].mean(), rel=1e-6)
        assert M[iu].std() == pytest.approx(D[iu].std(), rel=1e-6)
        assert np.allclose(M, M.T) and np.allclose(np.diag(M), 0)


def test_newick_contains_all_ids_and_balances():
    ids = ["a", "b", "c", "d"]
    D = np.array([[0, 1, 2, 2], [1, 0, 2, 2], [2, 2, 0, 1], [2, 2, 1, 0]], float)
    _, Z = ta.cophenetic_r(D)
    nwk = ta.to_newick(Z, ids)
    assert nwk.endswith(";") and nwk.count("(") == nwk.count(")")
    assert all(i in nwk for i in ids)


def test_cut_profile_counts_clusters_and_singletons():
    ids = ["a", "b", "c", "d", "e"]
    D = np.array([[0, 1, 2, 2, 5], [1, 0, 2, 2, 5], [2, 2, 0, 1, 5], [2, 2, 1, 0, 5], [5, 5, 5, 5, 0]], float)
    _, Z = ta.cophenetic_r(D)
    rows = {r["cut"]: r for r in ta.cut_profile(Z, ids, cuts=(0.5, 1.5, 3.0, 6.0))}
    assert rows[0.5]["clusters"] == 5
    assert rows[1.5]["sizes"] == [2, 2, 1] and rows[1.5]["singletons"] == 1
    assert rows[3.0]["clusters"] == 2
    assert rows[6.0]["clusters"] == 1
