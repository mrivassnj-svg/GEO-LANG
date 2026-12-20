"""The standardised stress scoring rule must be independent of coordinate scale."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import dimensionality_analysis as da  # noqa: E402
import validate_pca as vp  # noqa: E402

D_ORIG = [0.56, 0.62, 0.80, 0.91, 0.95, 0.70]
D_PROJ = [0.30, 0.50, 0.60, 0.95, 0.80, 0.55]


@pytest.mark.parametrize("mod", [da, vp])
@pytest.mark.parametrize("c", [0.01, 1.0, 37.0])
def test_stress_is_scale_invariant(mod, c):
    base = mod._kruskal_stress(D_ORIG, mod._optimal_scale(D_ORIG, D_PROJ))
    scaled = mod._kruskal_stress(D_ORIG, mod._optimal_scale(D_ORIG, [c * x for x in D_PROJ]))
    assert scaled == pytest.approx(base)


@pytest.mark.parametrize("mod", [da, vp])
def test_proportional_projection_has_zero_stress(mod):
    proj = [3.7 * x for x in D_ORIG]
    assert mod._kruskal_stress(D_ORIG, mod._optimal_scale(D_ORIG, proj)) == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize("mod", [da, vp])
def test_optimal_scale_never_worse_than_unscaled(mod):
    raw = mod._kruskal_stress(D_ORIG, D_PROJ)
    opt = mod._kruskal_stress(D_ORIG, mod._optimal_scale(D_ORIG, D_PROJ))
    assert opt <= raw + 1e-12


def test_degenerate_zero_projection_does_not_crash():
    assert da._optimal_scale([0.5, 0.6], [0.0, 0.0]) == [0.0, 0.0]
