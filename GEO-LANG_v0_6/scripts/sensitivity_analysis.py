"""
sensitivity_analysis.py — Dimension-weight sensitivity analysis for GEO-LANG.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/sensitivity_analysis.py [--corpus PATH] [--output PATH]

What it does
------------
1. Loads the pilot corpus and computes the baseline pairwise distance matrix
   with equal weights (w_d = 1 for all 8 dimensions).

2. Runs a one-at-a-time (OAT) sensitivity analysis: for each dimension d,
   it sweeps the weight of d over [0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 10.0]
   while holding all other weights at 1.0.  For each weight value it
   re-computes the full pairwise distance matrix and reports:
     - Mean absolute deviation (MAD) from the baseline
     - Rank correlation (Spearman ρ) of pair rankings vs baseline

3. Prints a ranked table of dimensions by their sensitivity (MAD at max weight).

Interpretation
--------------
A dimension with HIGH sensitivity (large MAD or low Spearman ρ when its weight
changes) has a large influence on the aggregate distance — it drives rankings.
A LOW-sensitivity dimension contributes little and might be pooled or removed
without changing the results materially.

This validates (or refutes) the equal-weight assumption in PHASES.md Phase V.

References
----------
Saltelli, A. et al. (2008) Global Sensitivity Analysis: The Primer.
Morris, M.D. (1991) Factorial sampling plans for preliminary computational
  experiments. Technometrics, 33(2), 161–174.

Dependencies: stdlib only (no numpy, no scipy).
Spearman ρ is computed without scipy using rank-based formula.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Allow running from the project root.
_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from geolang.compare import compare_all_pairs
from geolang.corpus import Corpus
from geolang.model import DIMENSIONS

DEFAULT_CORPUS = _ROOT / "data" / "pilot_corpus.json"
WEIGHT_SWEEP = [0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 10.0]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _pair_key(a: str, b: str) -> Tuple[str, str]:
    return (min(a, b), max(a, b))


def _compute_distance_matrix(
    corpus: Corpus,
    weights: Optional[Dict[str, float]] = None,
) -> Dict[Tuple[str, str], float]:
    """Return {(id_a, id_b): distance} for all comparable pairs."""
    results = compare_all_pairs(corpus, weights=weights)
    return {
        _pair_key(r.impl_id_a, r.impl_id_b): r.score
        for r in results
        if r.score is not None
    }


def _mean_absolute_deviation(
    baseline: Dict[Tuple[str, str], float],
    variant: Dict[Tuple[str, str], float],
) -> float:
    """MAD of distances in variant vs baseline over shared pairs."""
    shared = [k for k in baseline if k in variant]
    if not shared:
        return 0.0
    return sum(abs(variant[k] - baseline[k]) for k in shared) / len(shared)


def _rank_list(values: List[float]) -> List[float]:
    """Return fractional ranks for a list of values (ascending)."""
    n = len(values)
    indexed = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j < n - 1 and values[indexed[j]] == values[indexed[j + 1]]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0  # 1-based
        for k in range(i, j + 1):
            ranks[indexed[k]] = avg_rank
        i = j + 1
    return ranks


def _spearman_rho(xs: List[float], ys: List[float]) -> float:
    """Spearman rank correlation between two equal-length lists."""
    n = len(xs)
    if n < 2:
        return float("nan")
    rx = _rank_list(xs)
    ry = _rank_list(ys)
    d2 = sum((rx[i] - ry[i]) ** 2 for i in range(n))
    return 1.0 - 6.0 * d2 / (n * (n * n - 1))


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------

def run_sensitivity_analysis(
    corpus: Corpus,
    weight_sweep: List[float] = WEIGHT_SWEEP,
) -> Dict[str, dict]:
    """
    Run OAT sensitivity analysis.

    Returns
    -------
    {dim_id: {"mad": [...], "rho": [...], "weights": [...], "max_mad": float}}
    for each dimension, in DIMENSIONS order.
    """
    baseline = _compute_distance_matrix(corpus)
    pairs_sorted = sorted(baseline.keys())
    base_vals = [baseline[k] for k in pairs_sorted]

    results: Dict[str, dict] = {}
    for dim_id in DIMENSIONS:
        mads: List[float] = []
        rhos: List[float] = []
        for w in weight_sweep:
            weights = {d: 1.0 for d in DIMENSIONS}
            weights[dim_id] = w
            variant = _compute_distance_matrix(corpus, weights=weights)
            var_vals = [variant.get(k, baseline[k]) for k in pairs_sorted]
            mads.append(_mean_absolute_deviation(baseline, variant))
            rhos.append(_spearman_rho(base_vals, var_vals))
        results[dim_id] = {
            "weights": weight_sweep,
            "mad": mads,
            "rho": rhos,
            "max_mad": max(mads),
        }
    return results


def print_report(analysis: Dict[str, dict]) -> None:
    """Print a human-readable sensitivity table."""
    print()
    print("=" * 72)
    print("GEO-LANG — Dimension Weight Sensitivity Analysis")
    print("One-at-a-time (OAT): sweep each dimension weight, others fixed at 1.0")
    print("=" * 72)
    print()

    # Header
    print(f"{'Dimension':<18} {'Max MAD':>9} {'Spearman ρ @ max w':>20}  Verdict")
    print("-" * 72)

    ranked = sorted(analysis.items(), key=lambda kv: kv[1]["max_mad"], reverse=True)
    for dim_id, data in ranked:
        max_mad = data["max_mad"]
        rho_at_max = data["rho"][-1]  # Spearman ρ at highest weight
        verdict = (
            "HIGH influence"  if max_mad > 0.05
            else "moderate"   if max_mad > 0.01
            else "low"
        )
        print(f"{dim_id:<18} {max_mad:>9.5f} {rho_at_max:>20.5f}  {verdict}")

    print()
    print("Detail — MAD at each weight value:")
    print()
    weight_header = "  ".join(f"{w:>6.2f}" for w in list(analysis.values())[0]["weights"])
    print(f"{'Dimension':<18}  {weight_header}")
    print("-" * 72)
    for dim_id, data in ranked:
        row = "  ".join(f"{v:>6.4f}" for v in data["mad"])
        print(f"{dim_id:<18}  {row}")

    print()
    print("Detail — Spearman ρ at each weight value (1.0 = identical ranking):")
    print()
    print(f"{'Dimension':<18}  {weight_header}")
    print("-" * 72)
    for dim_id, data in ranked:
        row = "  ".join(f"{v:>6.4f}" for v in data["rho"])
        print(f"{dim_id:<18}  {row}")

    print()
    print("Interpretation:")
    print("  Max MAD > 0.05  → HIGH: dimension drives aggregate rankings.")
    print("  Max MAD 0.01–0.05 → moderate: noticeable but not dominant.")
    print("  Max MAD < 0.01  → low: safe to pool or down-weight.")
    print("  Spearman ρ < 0.90 → weight change materially re-orders pairs.")
    print()


def save_csv(analysis: Dict[str, dict], path: Path) -> None:
    """Save per-dimension MAD and ρ to a CSV file."""
    weights = list(analysis.values())[0]["weights"]
    headers = ["dim_id", "max_mad"] + [f"mad_w{w}" for w in weights] + [f"rho_w{w}" for w in weights]
    rows = []
    for dim_id, data in analysis.items():
        row = [dim_id, f"{data['max_mad']:.6f}"]
        row += [f"{v:.6f}" for v in data["mad"]]
        row += [f"{v:.6f}" for v in data["rho"]]
        rows.append(row)
    with open(path, "w") as f:
        f.write(",".join(headers) + "\n")
        for row in rows:
            f.write(",".join(row) + "\n")
    print(f"CSV saved to: {path}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="GEO-LANG dimension weight sensitivity analysis"
    )
    parser.add_argument(
        "--corpus", type=Path, default=DEFAULT_CORPUS,
        help=f"Path to corpus JSON (default: {DEFAULT_CORPUS})",
    )
    parser.add_argument(
        "--output", type=Path, default=None,
        help="Optional path to write CSV output",
    )
    args = parser.parse_args()

    print(f"Loading corpus: {args.corpus}")
    corpus = Corpus.load(str(args.corpus))
    print(f"  {len(corpus)} implementations, {len(corpus.impl_ids) * (len(corpus.impl_ids)-1) // 2} pairs")
    print("Running OAT sensitivity analysis ...")
    print(f"  Weight sweep: {WEIGHT_SWEEP}")

    analysis = run_sensitivity_analysis(corpus, weight_sweep=WEIGHT_SWEEP)
    print_report(analysis)

    if args.output:
        save_csv(analysis, args.output)


if __name__ == "__main__":
    main()
