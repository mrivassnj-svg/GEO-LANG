"""
sensitivity_analysis.py — Dimension-weight sensitivity analysis for GEO-LANG.

Usage
-----
    cd GEO-LANG_v0_6
    # Pilot corpus only (10 implementations, 45 pairs):
    python scripts/sensitivity_analysis.py [--corpus PATH] [--output PATH]

    # Synthetic corpus (N additional implementations, random vocabulary sampling):
    python scripts/sensitivity_analysis.py --synthetic N [--seed SEED]

What it does
------------
1. Loads the pilot corpus (or builds a synthetic corpus with N records)
   and computes the baseline pairwise distance matrix with equal weights
   (w_d = 1 for all 8 dimensions).

2. Runs a one-at-a-time (OAT) sensitivity analysis: for each dimension d,
   it sweeps the weight of d over [0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 10.0]
   while holding all other weights at 1.0.  For each weight value it
   re-computes the full pairwise distance matrix and reports:
     - Mean absolute deviation (MAD) from the baseline
     - Rank correlation (Spearman ρ) of pair rankings vs baseline

3. Prints a ranked table of dimensions by their sensitivity (MAD at max weight).

--synthetic N flag (MILESTONE_v0.8 open item)
----------------------------------------------
Synthesise N additional FeatureRecord objects by random vocabulary sampling
across the taxonomy.  Runs OAT analysis and compares with the pilot corpus
result.  MILESTONE_v0.8.md requires at least 30 synthetic implementations
(45+ pairs) to generalise the equal-weight claim.

Synthesis strategy:
  - For each SET dimension: draw a random subset of 2–6 canonical terms.
  - For F-EXECUTION (Categorical): draw one canonical term uniformly.
  - For F-COMPILATION: draw 3–7 stage nodes; add plausible linear edges.
  - For F-CONCURRENCY: draw 2–5 nodes; add 0–2 edges within those nodes.
  - All dimensions VERIFIED (synthetic data, maximal coverage, no UNKNOWN dims).
  - impl_id = "synthetic_{i}" with optional seed for reproducibility.

The seed controls the random number generator.  Use --seed 0 for a fully
deterministic reproducible run.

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
import random
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Allow running from the project root.
_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from geolang.compare import compare_all_pairs
from geolang.corpus import Corpus
from geolang.evidence import Annotated, EvidenceLevel
from geolang.model import (
    DIMENSIONS, FeatureRecord, PipelineGraph, ConcurrencyGraph,
)
from geolang.taxonomy import TAXONOMY, F_COMPILATION_STAGES

DEFAULT_CORPUS = _ROOT / "data" / "pilot_corpus.json"
WEIGHT_SWEEP = [0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 10.0]


# ---------------------------------------------------------------------------
# Synthetic corpus generation
# ---------------------------------------------------------------------------

def _build_synthetic_corpus(n: int, seed: Optional[int] = None) -> Corpus:
    """
    Build a synthetic Corpus of N FeatureRecords by random vocabulary sampling.

    Strategy (MILESTONE_v0.8 requirement):
      SET dimensions   — random subset of 2–6 canonical terms.
      CATEGORICAL (F-EXECUTION) — one term drawn uniformly.
      F-COMPILATION   — 3–7 stage nodes; plausible linear pipeline edges.
      F-CONCURRENCY   — 2–5 nodes; 0–2 edges within declared nodes.
      All dimensions  — EvidenceLevel.VERIFIED (maximum coverage, no UNKNOWN).
      impl_id         — "synthetic_{i}" for i in 0..N-1.

    Parameters
    ----------
    n:
        Number of synthetic FeatureRecords to generate.
    seed:
        Optional RNG seed for reproducibility.  None = non-deterministic.

    Returns
    -------
    A Corpus containing n synthetic records with impl_ids synthetic_0..synthetic_{n-1}.
    """
    rng = random.Random(seed)

    set_dims = ["F-PARADIGM", "F-TYPING", "F-MEMORY", "F-INTEROP", "F-CONTROL"]
    categorical_dims = ["F-EXECUTION"]

    records: List[FeatureRecord] = []
    for i in range(n):
        features: Dict[str, Annotated] = {}

        # SET-valued dimensions: random 2–6 term subset
        for dim_id in set_dims:
            vocab = sorted(TAXONOMY[dim_id])
            k = rng.randint(2, min(6, len(vocab)))
            value = frozenset(rng.sample(vocab, k))
            features[dim_id] = Annotated(value=value, level=EvidenceLevel.VERIFIED)

        # CATEGORICAL (F-EXECUTION): pick one term
        exec_vocab = sorted(TAXONOMY["F-EXECUTION"])
        features["F-EXECUTION"] = Annotated(
            value=rng.choice(exec_vocab),
            level=EvidenceLevel.VERIFIED,
        )

        # F-COMPILATION: 3–7 stage nodes + linear chain of edges (plausible pipeline)
        stage_vocab = sorted(F_COMPILATION_STAGES)
        n_stages = rng.randint(3, min(7, len(stage_vocab)))
        stage_nodes = rng.sample(stage_vocab, n_stages)
        # Build a linear pipeline: stage_0 → stage_1 → … → stage_{k-1}
        stage_edges = frozenset(
            (stage_nodes[j], stage_nodes[j + 1])
            for j in range(len(stage_nodes) - 1)
        )
        features["F-COMPILATION"] = Annotated(
            value=PipelineGraph(
                nodes=frozenset(stage_nodes),
                edges=stage_edges,
            ),
            level=EvidenceLevel.VERIFIED,
        )

        # F-CONCURRENCY: 2–5 nodes + 0–2 edges within those nodes
        conc_vocab = sorted(TAXONOMY["F-CONCURRENCY"])
        n_conc = rng.randint(2, min(5, len(conc_vocab)))
        conc_nodes = rng.sample(conc_vocab, n_conc)
        conc_edges: set = set()
        if len(conc_nodes) >= 2:
            n_edges = rng.randint(0, min(2, len(conc_nodes) - 1))
            # Sample undirected edges from the available node pairs
            possible = [
                frozenset({conc_nodes[p], conc_nodes[q]})
                for p in range(len(conc_nodes))
                for q in range(p + 1, len(conc_nodes))
            ]
            if possible and n_edges > 0:
                conc_edges = set(rng.sample(possible, min(n_edges, len(possible))))
        features["F-CONCURRENCY"] = Annotated(
            value=ConcurrencyGraph(
                nodes=frozenset(conc_nodes),
                edges=frozenset(conc_edges),
            ),
            level=EvidenceLevel.VERIFIED,
        )

        records.append(FeatureRecord(
            impl_id=f"synthetic_{i}",
            name=f"Synthetic-{i}",
            research_focus="synthetic sensitivity analysis record",
            features=features,
        ))

    # Build a Corpus from the in-memory records
    return Corpus(records)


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

def _print_comparison_table(pilot_analysis: Dict[str, dict],
                              synth_analysis: Dict[str, dict],
                              n_synth: int) -> None:
    """Print a side-by-side table comparing pilot vs synthetic OAT results."""
    print()
    print("=" * 80)
    print("Pilot vs Synthetic OAT Comparison")
    print(f"  Pilot corpus: 10 implementations (45 pairs)")
    print(f"  Synthetic corpus: {n_synth} implementations "
          f"({n_synth*(n_synth-1)//2} pairs)")
    print("=" * 80)
    print()
    print(f"{'Dimension':<18} {'Pilot MaxMAD':>13} {'Synth MaxMAD':>13} "
          f"{'Pilot ρ@max':>12} {'Synth ρ@max':>12}  {'Agreement':>10}")
    print("-" * 80)
    for dim_id in sorted(DIMENSIONS):
        p = pilot_analysis[dim_id]
        s = synth_analysis[dim_id]
        p_mad = p["max_mad"]
        s_mad = s["max_mad"]
        p_rho = p["rho"][-1]
        s_rho = s["rho"][-1]
        # Classify as "consistent" if both point to same sensitivity tier
        def _tier(mad):
            if mad > 0.05: return "HIGH"
            if mad > 0.01: return "moderate"
            return "low"
        agreement = "✓ consistent" if _tier(p_mad) == _tier(s_mad) else "⚠ diverges"
        print(f"{dim_id:<18} {p_mad:>13.5f} {s_mad:>13.5f} "
              f"{p_rho:>12.5f} {s_rho:>12.5f}  {agreement:>10}")
    print()
    print("Interpretation:")
    print("  'consistent' — pilot and synthetic agree on the sensitivity tier.")
    print("  'diverges'   — pilot/synthetic differ; re-run with larger N or different seed.")
    print()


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
    parser.add_argument(
        "--synthetic", type=int, default=0, metavar="N",
        help=(
            "Generate N synthetic FeatureRecords by random vocabulary sampling "
            "and run OAT analysis on them.  MILESTONE_v0.8 requires N >= 30. "
            "If --corpus is also given, prints a pilot-vs-synthetic comparison."
        ),
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="Random seed for synthetic corpus generation (default: non-deterministic).",
    )
    args = parser.parse_args()

    if args.synthetic > 0:
        # --- Synthetic mode ---
        n = args.synthetic
        print(f"Generating {n} synthetic FeatureRecords (seed={args.seed}) ...")
        synth_corpus = _build_synthetic_corpus(n, seed=args.seed)
        n_pairs = n * (n - 1) // 2
        print(f"  {n} implementations, {n_pairs} pairs")
        print("Running OAT sensitivity analysis on synthetic corpus ...")
        print(f"  Weight sweep: {WEIGHT_SWEEP}")
        synth_analysis = run_sensitivity_analysis(synth_corpus, weight_sweep=WEIGHT_SWEEP)
        print()
        print("=== Synthetic corpus OAT results ===")
        print_report(synth_analysis)

        if args.output:
            csv_path = args.output.with_stem(args.output.stem + f"_synthetic_{n}")
            save_csv(synth_analysis, csv_path)

        # Compare against pilot corpus if available
        pilot_path = args.corpus
        if pilot_path.exists():
            print(f"Loading pilot corpus for comparison: {pilot_path}")
            pilot_corpus = Corpus.load(str(pilot_path))
            pilot_analysis = run_sensitivity_analysis(pilot_corpus, weight_sweep=WEIGHT_SWEEP)
            _print_comparison_table(pilot_analysis, synth_analysis, n)
            if args.output:
                save_csv(pilot_analysis, args.output)
    else:
        # --- Standard pilot corpus mode ---
        print(f"Loading corpus: {args.corpus}")
        corpus = Corpus.load(str(args.corpus))
        n_impl = len(corpus.impl_ids)
        print(f"  {n_impl} implementations, {n_impl*(n_impl-1)//2} pairs")
        print("Running OAT sensitivity analysis ...")
        print(f"  Weight sweep: {WEIGHT_SWEEP}")

        analysis = run_sensitivity_analysis(corpus, weight_sweep=WEIGHT_SWEEP)
        print_report(analysis)

        if args.output:
            save_csv(analysis, args.output)


if __name__ == "__main__":
    main()
