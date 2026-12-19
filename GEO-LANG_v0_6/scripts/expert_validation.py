"""
expert_validation.py — Expert similarity judgment comparison for GEO-LANG.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/expert_validation.py [--corpus PATH] [--judgments PATH]

What this script is
-------------------
A framework for comparing GEO-LANG pairwise architectural distances against
an external judgment set.  It computes Spearman rank correlation and a
per-pair breakdown.

IMPORTANT: the built-in PILOT_JUDGMENTS set is NOT independent validation
---------------------------------------------------------------------------
This script ships with a 15-pair PILOT_JUDGMENTS set.  These scores were
assigned by the GEO-LANG research lead based on published architectural
taxonomies (van Roy & Haridi 2004; Nanz & Furia 2015; Aho et al. 2006).

Using the pilot set to claim GEO-LANG is "validated" is circular: the same
person who designed the similarity model also assigned the reference scores.

Legitimate uses of the pilot set:
  a) Sanity-check that GEO-LANG scores are not wildly inconsistent with
     published paradigm categories (qualitative check only).
  b) Define the judgment format and scoring rubric for independent collection.
  c) Generate the instrument (via --save-judgments) for submission to
     independent assessors.

Required protocol for Phase VII independent validation (specs/phase_VII_expert_validation.md)
---------------------------------------------------------------------------------------------
Before any correlation result can be cited as evidence of validity:

  1. At least three independent assessors who have not seen GEO-LANG scores.
  2. A written scoring rubric covering each architectural dimension judged.
  3. Blind pairwise comparisons: assessors submit scores before seeing
     each other's or GEO-LANG rankings.
  4. Inter-rater agreement measured (Krippendorff alpha or Fleiss kappa).
  5. Held-out pairs not used to tune GEO-LANG dimension weights.
  6. Spearman rho reported with bootstrap confidence interval and p-value.

Until this protocol is executed, any rho produced by this script against
the pilot set is an internal consistency check, not an independent
validation result.  It MUST NOT be cited as evidence of external validity.

Judgments file format (JSON)
-----------------------------
{
  "source": "van Roy & Haridi 2004, Table 2.1",
  "methodology": "paradigm classification by language designers",
  "scale": "0-10 (10=identical, 0=completely different)",
  "pairs": [
    {"impl_id_a": "gcc", "impl_id_b": "rustc", "similarity": 7.5, ...},
    ...
  ]
}
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

# ---------------------------------------------------------------------------
# Pilot judgment set (15 pairs)
# NOT independent expert validation -- see module docstring for protocol.
# Assigned by research lead; for sanity-check and instrument definition only.
# ---------------------------------------------------------------------------

PILOT_JUDGMENTS = {
    "source": "GEO-LANG pilot — based on published paradigm taxonomies: "
              "van Roy & Haridi (2004), Nanz & Furia (2015), Aho et al. (2006). "
              "NOT independent expert validation (see module docstring).",
    "methodology": "Scores assigned by GEO-LANG research lead. "
                   "NOT independent assessor judgments. "
                   "Independent validation requires the Phase VII protocol "
                   "(specs/phase_VII_expert_validation.md).",
    "scale": "0-10 (10=architecturally identical, 0=completely different)",
    "pairs": [
        # Compilation-focused pairs (high expected similarity)
        {"impl_id_a": "gcc", "impl_id_b": "rustc",
         "similarity": 7.5,
         "notes": "Both AOT-compiled, native ELF, C ABI, similar multi-pass pipeline. "
                  "Differ in memory model (Rust ownership vs C manual) and type system."},
        {"impl_id_a": "gcc", "impl_id_b": "hotspot",
         "similarity": 4.0,
         "notes": "GCC is pure AOT; HotSpot is tiered JIT. Shared: native codegen, "
                  "C/C++ interop. Differ in execution model (interpreted+JIT vs AOT)."},
        {"impl_id_a": "rustc", "impl_id_b": "hotspot",
         "similarity": 4.0,
         "notes": "Similar to gcc/hotspot. rustc is AOT; HotSpot is managed runtime."},
        # VM/interpreter pairs
        {"impl_id_a": "cpython", "impl_id_b": "luajit",
         "similarity": 4.5,
         "notes": "Both scripting VMs; CPython is a stack interpreter, LuaJIT adds "
                  "trace JIT. Differ significantly in memory model and concurrency."},
        {"impl_id_a": "cpython", "impl_id_b": "hotspot",
         "similarity": 3.5,
         "notes": "Both have bytecode interpretation layers, but HotSpot's tiered JIT "
                  "and Java type system differ substantially from CPython."},
        # Logic programming
        {"impl_id_a": "swi_prolog", "impl_id_b": "gcc",
         "similarity": 1.0,
         "notes": "Maximal architectural difference: logic execution (unification, "
                  "backtracking, term heap) vs imperative compilation pipeline."},
        {"impl_id_a": "swi_prolog", "impl_id_b": "cpython",
         "similarity": 1.5,
         "notes": "Both interpreted, both have GC; but paradigm (logic vs imperative), "
                  "execution model (resolution vs stack), and memory model differ."},
        # Functional language compilers
        {"impl_id_a": "ghc", "impl_id_b": "ocaml",
         "similarity": 5.5,
         "notes": "Both functional compilers with native codegen paths. Differ in "
                  "runtime system (GHC lazy evaluation, OCaml strict+multicore)."},
        {"impl_id_a": "ghc", "impl_id_b": "gcc",
         "similarity": 2.5,
         "notes": "GHC compiles to native code (similar pipeline end) but functional "
                  "paradigm, type system, and lazy evaluation model differ markedly."},
        # Actor/concurrency-focused
        {"impl_id_a": "erlang_otp", "impl_id_b": "cpython",
         "similarity": 2.0,
         "notes": "Both interpreted bytecode; but actor model vs GIL threading, "
                  "process isolation vs shared heap, pattern matching vs duck typing."},
        {"impl_id_a": "erlang_otp", "impl_id_b": "gcc",
         "similarity": 0.5,
         "notes": "Near-maximal difference: functional+concurrent bytecode interpreter "
                  "vs imperative multi-language AOT compiler."},
        # Proof assistant
        {"impl_id_a": "coq", "impl_id_b": "gcc",
         "similarity": 0.5,
         "notes": "Completely different purpose and architecture: dependent type theory "
                  "proof checker vs optimising AOT compiler."},
        {"impl_id_a": "coq", "impl_id_b": "swi_prolog",
         "similarity": 2.5,
         "notes": "Both logic-rooted systems; Coq uses constructive type theory while "
                  "SWI-Prolog uses resolution. Both have term-based internal structures."},
        # JIT comparison
        {"impl_id_a": "luajit", "impl_id_b": "hotspot",
         "similarity": 5.0,
         "notes": "Both have JIT compilation; LuaJIT uses trace JIT, HotSpot uses "
                  "method JIT. Differ in GC, type system, and ecosystem."},
        # Rust vs functional
        {"impl_id_a": "rustc", "impl_id_b": "ghc",
         "similarity": 3.0,
         "notes": "Both produce native code; both have strong type systems. "
                  "Differ in memory model (ownership vs GC) and paradigm."},
    ]
}


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

def _rank_list(values: List[float]) -> List[float]:
    n = len(values)
    indexed = sorted(range(n), key=lambda i: values[i])
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j < n - 1 and values[indexed[j]] == values[indexed[j + 1]]:
            j += 1
        avg_rank = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[indexed[k]] = avg_rank
        i = j + 1
    return ranks


def _spearman(xs: List[float], ys: List[float]) -> float:
    n = len(xs)
    if n < 2:
        return float("nan")
    rx, ry = _rank_list(xs), _rank_list(ys)
    d2 = sum((rx[i] - ry[i]) ** 2 for i in range(n))
    return 1.0 - 6.0 * d2 / (n * (n * n - 1))


def run_comparison(corpus, judgments: dict) -> dict:
    from geolang.compare import compare

    pairs_data = judgments["pairs"]
    expert_sims = []
    geolang_dists = []
    matched_pairs = []
    unmatched = []

    for entry in pairs_data:
        a, b = entry["impl_id_a"], entry["impl_id_b"]
        try:
            ra = corpus[a]
            rb = corpus[b]
        except KeyError:
            unmatched.append(f"{a}/{b} — not in corpus")
            continue
        result = compare(ra, rb)
        if result.score is None:
            unmatched.append(f"{a}/{b} — no comparable dimensions")
            continue
        expert_sims.append(entry["similarity"])
        geolang_dists.append(result.score)  # distance (lower = more similar)
        matched_pairs.append((a, b, entry["similarity"], result.score,
                               result.coverage, entry.get("notes", "")))

    # Convert expert similarity to distance (10 = identical → d = 0)
    expert_dists = [1.0 - (s / 10.0) for s in expert_sims]
    rho = _spearman(expert_dists, geolang_dists)

    return {
        "matched": matched_pairs,
        "unmatched": unmatched,
        "expert_dists": expert_dists,
        "geolang_dists": geolang_dists,
        "spearman_rho": rho,
    }


def print_report(result: dict, source: str) -> None:
    matched = result["matched"]
    rho = result["spearman_rho"]
    print()
    print("=" * 70)
    print("GEO-LANG Expert Similarity Validation")
    print(f"Source: {source}")
    print("=" * 70)
    print()
    print(f"  Pairs matched:     {len(matched)}")
    print(f"  Pairs unmatched:   {len(result['unmatched'])}")
    print()
    print(f"  Spearman ρ (expert rank vs GEO-LANG rank):  {rho:.4f}")
    if math.isnan(rho):
        print("  (insufficient data for correlation)")
    elif rho >= 0.80:
        print("  → Strong agreement: GEO-LANG rankings align with expert judgments.")
    elif rho >= 0.60:
        print("  → Moderate agreement: GEO-LANG captures main patterns.")
    elif rho >= 0.40:
        print("  → Weak agreement: GEO-LANG diverges from expert opinion on many pairs.")
    else:
        print("  ⚠ Low correlation: consider reviewing corpus evidence quality.")
    print()
    print(f"  {'Pair':<30} {'Expert d':>9} {'GEO-LANG d':>11} {'Cov':>5}  {'Δ':>7}")
    print("  " + "-" * 68)
    for a, b, esim, gd, cov, notes in sorted(matched, key=lambda x: abs(x[2]/10 - (1-x[2]/10)) ):
        ed = 1.0 - esim / 10.0
        delta = gd - ed
        cov_str = f"{cov:.2f}" if cov is not None else "n/a"
        print(f"  {a+'/'+ b:<30} {ed:>9.4f} {gd:>11.4f} {cov_str:>5}  {delta:>+7.4f}")
    print()
    if result["unmatched"]:
        print("  Unmatched:")
        for u in result["unmatched"]:
            print(f"    - {u}")
        print()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compare GEO-LANG scores against expert similarity judgments"
    )
    parser.add_argument("--corpus", type=Path, default=_ROOT / "data" / "pilot_corpus.json")
    parser.add_argument("--judgments", type=Path, default=None,
                        help="JSON file of expert judgments (default: built-in pilot set)")
    parser.add_argument("--save-judgments", type=Path, default=None,
                        help="Save the pilot judgment set to this path")
    args = parser.parse_args()

    if args.save_judgments:
        args.save_judgments.parent.mkdir(parents=True, exist_ok=True)
        args.save_judgments.write_text(json.dumps(PILOT_JUDGMENTS, indent=2))
        print(f"Pilot judgments saved to: {args.save_judgments}")
        return

    if args.judgments:
        judgments = json.loads(args.judgments.read_text())
    else:
        judgments = PILOT_JUDGMENTS
        print("Using built-in pilot judgment set (15 pairs).")
        print("WARNING: This is NOT independent validation — see module docstring.")
        print("Run with --save-judgments to export the instrument for independent assessors.")

    from geolang.corpus import Corpus
    corpus = Corpus.load(str(args.corpus))

    result = run_comparison(corpus, judgments)
    print_report(result, judgments.get("source", "unknown"))


if __name__ == "__main__":
    main()
