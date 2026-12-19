"""
run_experiments.py — Reproducible experiment runner for GEO-LANG research.

Usage
-----
    cd GEO-LANG_v0_6
    python scripts/run_experiments.py [--corpus PATH] [--output-dir DIR] [--all]

This script produces all primary research outputs in a single reproducible run:

  1. Full pairwise distance matrix   → output/pairwise_distances.csv
  2. Per-dimension similarity table  → output/per_dimension_similarity.csv
  3. Dimension sensitivity report    → output/sensitivity_analysis.csv
  4. Corpus validation report        → output/corpus_validation.txt
  5. Geometry status audit           → output/geometry_status.txt
  6. PCA coordinates                 → output/pca_coords.csv
  7. Run manifest (versions, hashes) → output/manifest.json

All outputs are deterministic — no random state, no network calls.
The manifest records GEO-LANG version, Python version, corpus file hash,
and a SHA-256 of each output file so the full run can be verified later.

Dependencies: stdlib only (no numpy required; PCA uses pure-Python fallback).
Optional: numpy + matplotlib for the PCA plot image.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from geolang import __version__
from geolang.compare import compare_all_pairs
from geolang.corpus import Corpus
from geolang.embed import encode_record
from geolang.model import DIMENSIONS, GeometryStatus
from geolang.taxonomy import get_vocabulary_for_dimension

DEFAULT_CORPUS = _ROOT / "data" / "pilot_corpus.json"
DEFAULT_OUTPUT = _ROOT / "output"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_str(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


# ---------------------------------------------------------------------------
# Experiment 1: Pairwise distance matrix
# ---------------------------------------------------------------------------

def run_pairwise(corpus: Corpus, out: Path) -> None:
    print("  [1/6] Pairwise distance matrix ...")
    pairs = compare_all_pairs(corpus)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl_id_a", "impl_id_b", "distance", "coverage",
                    "n_active_dims", "n_total_dims"])
        for r in sorted(pairs, key=lambda x: (x.impl_id_a, x.impl_id_b)):
            d = r.score
            cov = r.coverage
            n_active = sum(1 for d_ in r.dimensions if d_.similarity is not None)
            w.writerow([
                r.impl_id_a, r.impl_id_b,
                f"{d:.8f}" if d is not None else "",
                f"{cov:.4f}" if cov is not None else "",
                n_active,
                len(r.dimensions),
            ])
    print(f"      → {out}")


# ---------------------------------------------------------------------------
# Experiment 2: Per-dimension similarity table
# ---------------------------------------------------------------------------

def run_per_dimension(corpus: Corpus, out: Path) -> None:
    print("  [2/6] Per-dimension similarity table ...")
    pairs = compare_all_pairs(corpus)
    dim_ids = list(DIMENSIONS.keys())
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl_id_a", "impl_id_b"] + dim_ids)
        for r in sorted(pairs, key=lambda x: (x.impl_id_a, x.impl_id_b)):
            row = [r.impl_id_a, r.impl_id_b]
            dim_map = {d.dimension_id: d.similarity for d in r.dimensions}
            for dim_id in dim_ids:
                s = dim_map.get(dim_id)
                row.append(f"{s:.6f}" if s is not None else "")
            w.writerow(row)
    print(f"      → {out}")


# ---------------------------------------------------------------------------
# Experiment 3: Dimension sensitivity analysis
# ---------------------------------------------------------------------------

def run_sensitivity(corpus: Corpus, out: Path) -> None:
    print("  [3/6] Dimension sensitivity analysis ...")
    # Import the sensitivity runner from the scripts dir
    scripts_dir = Path(__file__).parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    from sensitivity_analysis import run_sensitivity_analysis, save_csv
    analysis = run_sensitivity_analysis(corpus)
    save_csv(analysis, out)
    print(f"      → {out}")


# ---------------------------------------------------------------------------
# Experiment 4: Corpus validation
# ---------------------------------------------------------------------------

def run_validation(corpus: Corpus, out: Path) -> None:
    print("  [4/6] Corpus validation report ...")
    report = corpus.validate()
    lines = [
        f"GEO-LANG corpus validation — {len(corpus)} implementations",
        f"Valid: {report.is_valid}",
        f"Errors: {len([i for i in report.issues if i.level == 'error'])}",
        f"Warnings: {len([i for i in report.issues if i.level == 'warning'])}",
        "",
    ]
    if report.issues:
        lines.append("Issues:")
        for issue in report.issues:
            lines.append(f"  [{issue.level.upper()}] {issue.impl_id}/{issue.dim_id}: {issue.message}")
    else:
        lines.append("No issues found.")
    out.write_text("\n".join(lines))
    print(f"      → {out}")


# ---------------------------------------------------------------------------
# Experiment 5: Geometry status audit
# ---------------------------------------------------------------------------

def run_geometry_audit(out: Path) -> None:
    print("  [5/6] Geometry status audit ...")
    lines = [
        "GEO-LANG geometry status per dimension",
        "=" * 50,
        "",
    ]
    for dim_id, dim in DIMENSIONS.items():
        status = dim.geometry_status.value.upper()
        lines.append(f"  {dim_id:<18}  {status:<12}  {dim.math_repr.value}")
    exact = [d for d, dim in DIMENSIONS.items() if dim.geometry_status == GeometryStatus.EXACT]
    approx = [d for d, dim in DIMENSIONS.items() if dim.geometry_status == GeometryStatus.APPROXIMATE]
    lines += [
        "",
        f"EXACT ({len(exact)}):       " + ", ".join(exact),
        f"APPROXIMATE ({len(approx)}): " + ", ".join(approx),
    ]
    out.write_text("\n".join(lines))
    print(f"      → {out}")


# ---------------------------------------------------------------------------
# Experiment 6: PCA coordinates
# ---------------------------------------------------------------------------

def run_pca(corpus: Corpus, out: Path) -> None:
    print("  [6/6] PCA coordinates ...")
    scripts_dir = Path(__file__).parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))

    from plot_pca import pca_2d  # pure-Python fallback always available

    ids = list(corpus.impl_ids)
    shared_vocabs = {d: get_vocabulary_for_dimension(d) for d in DIMENSIONS}
    encoded = [encode_record(corpus[iid], vocabularies=shared_vocabs) for iid in ids]
    vectors = [e.vector for e in encoded]
    coords = pca_2d(vectors)

    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["impl_id", "pc1", "pc2"])
        for iid, (x, y) in zip(ids, coords):
            w.writerow([iid, f"{x:.8f}", f"{y:.8f}"])
    print(f"      → {out}")


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------

def write_manifest(
    corpus_path: Path,
    output_dir: Path,
    output_files: list[Path],
) -> None:
    manifest = {
        "geolang_version": __version__,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "timestamp_utc": datetime.now(tz=timezone.utc).isoformat(),
        "corpus": {
            "path": str(corpus_path),
            "sha256": _sha256_file(corpus_path),
        },
        "outputs": {
            p.name: _sha256_file(p) for p in output_files if p.exists()
        },
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"      → {manifest_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="GEO-LANG reproducible experiment runner"
    )
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--all", action="store_true",
                        help="Run all experiments (default when no flags given)")
    args = parser.parse_args()

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)

    print(f"GEO-LANG v{__version__} — Reproducible Experiment Runner")
    print(f"Corpus:     {args.corpus}")
    print(f"Output dir: {out}")
    print()

    corpus = Corpus.load(str(args.corpus))
    print(f"Loaded {len(corpus)} implementations.")
    print()

    output_files = []

    p1 = out / "pairwise_distances.csv"
    run_pairwise(corpus, p1)
    output_files.append(p1)

    p2 = out / "per_dimension_similarity.csv"
    run_per_dimension(corpus, p2)
    output_files.append(p2)

    p3 = out / "sensitivity_analysis.csv"
    run_sensitivity(corpus, p3)
    output_files.append(p3)

    p4 = out / "corpus_validation.txt"
    run_validation(corpus, p4)
    output_files.append(p4)

    p5 = out / "geometry_status.txt"
    run_geometry_audit(p5)
    output_files.append(p5)

    p6 = out / "pca_coords.csv"
    run_pca(corpus, p6)
    output_files.append(p6)

    print()
    write_manifest(args.corpus, out, output_files)
    print()
    print(f"Done. {len(output_files) + 1} files written to {out}/")


if __name__ == "__main__":
    main()
