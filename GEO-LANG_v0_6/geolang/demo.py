"""
demo.py — GEO-LANG v0.6 demonstration script.

Usage:
    python -m geolang.demo
    python geolang/demo.py

Demonstrates:
  1. Loading and validating the pilot corpus
  2. Evidence audit per implementation
  3. Classification summary for each implementation
  4. All pairwise comparisons (INFERRED excluded by default)
  5. Research question assessment
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly as a script from either the package root or the
# geolang sub-directory.
_HERE = Path(__file__).parent
_ROOT = _HERE.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from geolang.classify import summarise_corpus
from geolang.compare import compare, compare_all_pairs
from geolang.corpus import Corpus
from geolang.export import export_comparisons, export_corpus
from geolang.model import EmpiricalMeasurement


CORPUS_PATH     = _ROOT / "data" / "pilot_corpus.json"
EMPIRICAL_PATH  = _ROOT / "data" / "empirical_corpus.json"
RULE = "=" * 72


def section(title: str) -> None:
    print(f"\n{RULE}")
    print(f"  {title}")
    print(RULE)


def run_demo() -> None:
    # ------------------------------------------------------------------
    # 1. Load & validate
    # ------------------------------------------------------------------
    section("1 · Loading pilot corpus")
    corpus = Corpus.load(CORPUS_PATH)
    print(f"  Loaded {len(corpus)} implementations: {corpus.impl_ids}")

    report = corpus.validate()
    if report.is_valid:
        print("  Validation : PASSED")
    else:
        print("  Validation : FAILED")
    if report.warnings:
        print(f"  Warnings   : {len(report.warnings)}")
        for w in report.warnings:
            print(f"    {w}")
    if report.errors:
        print(f"  Errors     : {len(report.errors)}")
        for e in report.errors:
            print(f"    {e}")

    # ------------------------------------------------------------------
    # 2. Evidence audit
    # ------------------------------------------------------------------
    section("2 · Evidence audit  (CONFLICTING = documented disagreement, excluded from comparison)")
    for audit in corpus.audit():
        print(f"  {audit}")

    # ------------------------------------------------------------------
    # 2b. CONFLICTING dimensions — expose the disagreements
    # ------------------------------------------------------------------
    section("2b · CONFLICTING dimensions")
    from geolang.evidence import EvidenceLevel as EL
    found_any = False
    for record in corpus:
        for dim_id, ann in record.features.items():
            if ann.level is EL.CONFLICTING:
                found_any = True
                print(f"  {record.name} / {dim_id}:")
                print(f"    Note    : {ann.note or '—'}")
                if ann.conflicting_values:
                    for i, cv in enumerate(ann.conflicting_values, 1):
                        print(f"    Claim {i} : {cv.get('value', '?')}")
                        if cv.get("note"):
                            print(f"              {cv['note']}")
                        if cv.get("source"):
                            print(f"              [{cv['source']}]")
                print()
    if not found_any:
        print("  No CONFLICTING dimensions in this corpus.")

    # ------------------------------------------------------------------
    # 3. Classification summaries
    # ------------------------------------------------------------------
    section("3 · Classification summaries")
    for summary in summarise_corpus(corpus):
        summary.print_table()

    # ------------------------------------------------------------------
    # 4. Pairwise comparisons (INFERRED excluded by default)
    # ------------------------------------------------------------------
    section("4 · Pairwise comparisons  [INFERRED excluded, CONFLICTING skipped]")
    results = compare_all_pairs(corpus, include_inferred=False)
    for r in results:
        r.print_report()

    # ------------------------------------------------------------------
    # 5. Research question assessment
    # ------------------------------------------------------------------
    section("5 · Research question")
    print(
        "  Q: Can four materially different programming language implementations\n"
        "     be represented using one extensible mathematical ontology without\n"
        "     erasing their architectural differences?\n"
    )

    scores = [(r.impl_id_a, r.impl_id_b, r.score) for r in results if r.score is not None]
    if scores:
        avg = sum(s for _, _, s in scores) / len(scores)
        min_pair = min(scores, key=lambda x: x[2])
        max_pair = max(scores, key=lambda x: x[2])
        print(f"  Average pairwise similarity : {avg:.3f}")
        print(f"  Most similar pair           : {max_pair[0]} / {max_pair[1]}  ({max_pair[2]:.3f})")
        print(f"  Most distinct pair          : {min_pair[0]} / {min_pair[1]}  ({min_pair[2]:.3f})")
        print()
        if avg < 0.6:
            print(
                "  → The low average similarity confirms that architectural differences\n"
                "    are preserved — the ontology does NOT collapse distinct systems.\n"
            )
        else:
            print(
                "  → The moderate/high similarity requires investigation: some feature\n"
                "    dimensions may be insufficiently discriminative.\n"
            )
    else:
        print("  → Insufficient comparable data for quantitative assessment.")

    # ------------------------------------------------------------------
    # 6. EMPIRICAL layer
    # ------------------------------------------------------------------
    section("6 · EMPIRICAL evidence layer")
    empirical = Corpus.load(EMPIRICAL_PATH)
    emp_report = empirical.validate()
    if emp_report.is_valid:
        print("  Empirical corpus validation : PASSED")
    else:
        print("  Empirical corpus validation : FAILED")
        for e in emp_report.errors:
            print(f"    {e}")

    merged = corpus.merge(empirical)
    print(f"\n  Merged corpus: {len(merged)} implementations")
    print("  Empirical dimensions per implementation:")
    for record in merged:
        emp_dims = [
            dim_id for dim_id, ann in record.features.items()
            if isinstance(ann.value, EmpiricalMeasurement)
        ]
        if emp_dims:
            print(f"    {record.impl_id}: {emp_dims}")

    # Pairwise empirical comparison (EMPIRICAL vs EMPIRICAL only — same dims)
    print()
    print("  Pairwise EMPIRICAL similarity (F-MEMORY + F-COMPILATION):")
    empirical_dims = ["F-MEMORY", "F-COMPILATION"]
    emp_recs = list(empirical)
    emp_pairs = [
        compare(emp_recs[i], emp_recs[j], restrict_to=empirical_dims)
        for i in range(len(emp_recs))
        for j in range(i + 1, len(emp_recs))
    ]
    for r in emp_pairs:
        score_str = f"{r.score:.4f}" if r.score is not None else "N/A"
        print(f"    {r.impl_id_a:12} vs {r.impl_id_b:12}  score={score_str}")
        for dc in r.dimensions:
            if dc.similarity is not None:
                print(f"      {dc.dimension_id:<18}  sim={dc.similarity:.4f}")
            else:
                print(f"      {dc.dimension_id:<18}  SKIPPED ({dc.skipped_reason})")

    # ------------------------------------------------------------------
    # 7. Export
    # ------------------------------------------------------------------
    section("7 · Exporting results")
    out_corpus = _ROOT / "data" / "pilot_corpus_export.json"
    out_cmp    = _ROOT / "data" / "comparison_results.json"
    export_corpus(corpus, out_corpus)
    export_comparisons(results, out_cmp)
    print(f"  Corpus export  → {out_corpus.relative_to(_ROOT)}")
    print(f"  Comparisons    → {out_cmp.relative_to(_ROOT)}")

    # ------------------------------------------------------------------
    # 8. Term provenance — nomenclature alignment table
    # ------------------------------------------------------------------
    section("8 · Term provenance  (canonical GEO-LANG name ↔ implementation native name)")
    from geolang.provenance import ProvenanceIndex
    idx = corpus.provenance()

    print(f"  Total canonical terms mapped  : {len(idx.all_canonical_terms())}")
    print(f"  Implementations with mappings : {len(idx.impl_ids())}")
    print()

    # Print alignment table for selected canonical terms that appear across
    # multiple implementations — these reveal shared ontological nodes under
    # different native names.
    highlight_terms = [
        ("F-COMPILATION", "HIR",          "High-level IR"),
        ("F-COMPILATION", "LIR",          "Low-level IR"),
        ("F-COMPILATION", "optimizer",    "Optimizer stage"),
        ("F-COMPILATION", "lowering",     "Lowering stage"),
        ("F-COMPILATION", "bytecode_emitter", "Bytecode emitter"),
        ("F-CONCURRENCY", "os_threads",   "OS threads"),
        ("F-CONTROL",     "imprecise_exceptions", "Imprecise exceptions"),
    ]

    for dim_id, canonical, label in highlight_terms:
        alignment = idx.align(canonical)
        if not alignment:
            continue
        print(f"  ── {label}  ({dim_id}/{canonical!r}) ──")
        for impl_id in sorted(alignment):
            native = alignment[impl_id]
            eq = "=" if native == canonical else "≅"
            print(f"      {impl_id:<14} {eq}  {native}")
        print()

    # Also print the full term_maps for one implementation in detail.
    section_impl = "gcc"
    print(f"  Full term map for '{section_impl}':")
    for dim_id in sorted(corpus[section_impl].term_maps):
        print(f"    {dim_id}:")
        for tm in corpus[section_impl].term_maps[dim_id]:
            print(f"      {tm}")

    print(f"\n{RULE}")
    print("  Demo complete.")
    print(RULE)


if __name__ == "__main__":
    run_demo()
