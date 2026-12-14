"""
compare.py — Scoped pairwise comparison for GEO-LANG v0.6.

Design rules
------------
1. INFERRED values are excluded from default comparisons.
2. UNKNOWN / NOT_APPLICABLE / CONFLICTING values are never compared.
3. Comparison is symmetric and operates only on the intersection of
   comparable dimensions between two records.
4. The result carries both a numeric score and a per-dimension breakdown
   so that the user can inspect exactly what was matched or not.

Similarity score (Jaccard-like)
--------------------------------
For each comparable dimension, the per-dimension similarity is computed
according to the dimension's MathRepr:

  SET / SET_OR_RELATION  → Jaccard index   |A ∩ B| / |A ∪ B|
  CATEGORICAL            → 1 if equal else 0
  DIRECTED_GRAPH / GRAPH → Jaccard on node sets  (stage names)
  RELATION               → Jaccard on element sets
  SEMANTIC               → Jaccard on element sets

The final score is the mean of per-dimension similarities over the
intersection of comparable dimensions.  When the intersection is empty the
score is None (not 0 — that would be a false claim of total dissimilarity).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import math

from .evidence import Annotated, EvidenceLevel
from .model import DIMENSIONS, EmpiricalMeasurement, FeatureRecord, MathRepr, PipelineGraph


# ---------------------------------------------------------------------------
# Per-dimension comparison result
# ---------------------------------------------------------------------------

@dataclass
class DimensionComparison:
    dimension_id: str
    value_a: Any
    value_b: Any
    level_a: EvidenceLevel
    level_b: EvidenceLevel
    similarity: Optional[float]   # None if not comparable
    skipped_reason: Optional[str] = None

    def __str__(self) -> str:
        if self.similarity is None:
            return (
                f"  {self.dimension_id:<18}  SKIPPED  ({self.skipped_reason})"
            )
        return (
            f"  {self.dimension_id:<18}  sim={self.similarity:.3f}"
            f"  [{self.level_a.value}] vs [{self.level_b.value}]"
        )


# ---------------------------------------------------------------------------
# Comparison result
# ---------------------------------------------------------------------------

@dataclass
class ComparisonResult:
    impl_id_a: str
    impl_id_b: str
    include_inferred: bool
    dimensions: List[DimensionComparison] = field(default_factory=list)

    @property
    def compared_dimensions(self) -> List[DimensionComparison]:
        return [d for d in self.dimensions if d.similarity is not None]

    @property
    def skipped_dimensions(self) -> List[DimensionComparison]:
        return [d for d in self.dimensions if d.similarity is None]

    @property
    def score(self) -> Optional[float]:
        """Mean similarity over compared dimensions; None if none comparable."""
        c = self.compared_dimensions
        if not c:
            return None
        return sum(d.similarity for d in c) / len(c)

    def print_report(self) -> None:
        a, b = self.impl_id_a, self.impl_id_b
        score_str = f"{self.score:.4f}" if self.score is not None else "N/A"
        inferred_str = "included" if self.include_inferred else "excluded"
        print(f"=== Comparison: {a}  vs  {b} ===")
        print(f"    Overall score : {score_str}  (INFERRED {inferred_str})")
        print(f"    Compared dims : {len(self.compared_dimensions)}/{len(DIMENSIONS)}")
        print()
        for dc in self.dimensions:
            print(dc)
        print()


# ---------------------------------------------------------------------------
# Value similarity helpers
# ---------------------------------------------------------------------------

def _to_frozenset(value: Any) -> frozenset:
    """Coerce a value to a frozenset for Jaccard computation."""
    if value is None:
        return frozenset()
    if isinstance(value, (frozenset, set)):
        return frozenset(value)
    if isinstance(value, list):
        return frozenset(value)
    if isinstance(value, str):
        return frozenset({value})
    return frozenset({value})


def _jaccard_sets(a: Any, b: Any) -> float:
    """Jaccard similarity over two set-coercible values."""
    sa, sb = _to_frozenset(a), _to_frozenset(b)
    if not sa and not sb:
        return 1.0   # Both empty → identical (vacuously true)
    intersection = len(sa & sb)
    union = len(sa | sb)
    return intersection / union if union else 0.0


def _jaccard_graphs(a: PipelineGraph, b: PipelineGraph) -> float:
    """
    Graph similarity: 0.5 × Jaccard(nodes) + 0.5 × Jaccard(edges).

    Equal weight to structure (edges) and vocabulary (nodes).
    Both empty → 1.0 (vacuously identical).
    """
    if not a.nodes and not b.nodes:
        return 1.0
    node_sim = _jaccard_sets(a.nodes, b.nodes)
    edge_sim = _jaccard_sets(a.edges, b.edges)
    return 0.5 * node_sim + 0.5 * edge_sim


def _cosine_similarity(a: EmpiricalMeasurement, b: EmpiricalMeasurement) -> Optional[float]:
    """
    Cosine similarity between two EmpiricalMeasurements over shared metrics.

    Only metrics present in both measurements contribute.
    Returns None if no metrics overlap (not 0 — that would be misleading).
    Uses log-normalisation to handle metrics spanning different orders of magnitude.
    """
    shared = [k for k in a.metric_names() if k in b.metrics]
    if not shared:
        return None

    def _safe_log(x: float) -> float:
        return math.log1p(abs(x)) * (1 if x >= 0 else -1)

    va = [_safe_log(a.metrics[k]["value"]) for k in shared]
    vb = [_safe_log(b.metrics[k]["value"]) for k in shared]

    dot = sum(x * y for x, y in zip(va, vb))
    mag_a = math.sqrt(sum(x * x for x in va))
    mag_b = math.sqrt(sum(x * x for x in vb))

    if mag_a == 0 or mag_b == 0:
        return 1.0 if va == vb else 0.0

    # Cosine similarity is in [-1, 1]; scale to [0, 1]
    return (dot / (mag_a * mag_b) + 1.0) / 2.0


def _dim_similarity(
    dim_id: str,
    ann_a: Annotated,
    ann_b: Annotated,
    compare_mixed_evidence: bool = False,
) -> Optional[float]:
    """
    Compute per-dimension similarity between two annotated values.

    Returns None when value types are incompatible (e.g. VERIFIED set vs
    EMPIRICAL measurement) unless compare_mixed_evidence=True.
    """
    dim = DIMENSIONS[dim_id]
    va, vb = ann_a.value, ann_b.value

    # Mixed evidence type guard: EMPIRICAL measurements vs structural values
    # are epistemically incompatible unless explicitly unlocked.
    a_empirical = isinstance(va, EmpiricalMeasurement)
    b_empirical = isinstance(vb, EmpiricalMeasurement)
    if a_empirical != b_empirical:
        if not compare_mixed_evidence:
            return None   # Caller will record as skipped with reason
        # Mixed mode: treat the structural side as having no metrics
        return None   # Still None — no sensible numeric comparison possible

    # Both EMPIRICAL → cosine similarity on shared metrics
    if a_empirical and b_empirical:
        return _cosine_similarity(va, vb)

    if dim.math_repr == MathRepr.CATEGORICAL:
        return 1.0 if va == vb else 0.0

    # F-COMPILATION uses PipelineGraph — node+edge Jaccard
    if dim_id == "F-COMPILATION":
        if isinstance(va, PipelineGraph) and isinstance(vb, PipelineGraph):
            return _jaccard_graphs(va, vb)
        # Fallback for legacy flat lists (before migration)
        return _jaccard_sets(va, vb)

    # All other set/relation dimensions: Jaccard on element sets.
    return _jaccard_sets(va, vb)


# ---------------------------------------------------------------------------
# Public comparison function
# ---------------------------------------------------------------------------

def compare(
    record_a: FeatureRecord,
    record_b: FeatureRecord,
    include_inferred: bool = False,
    compare_mixed_evidence: bool = False,
    restrict_to: Optional[List[str]] = None,
) -> ComparisonResult:
    """
    Compare two FeatureRecords across all (or a subset of) dimensions.

    Parameters
    ----------
    record_a, record_b:
        The two implementations to compare.
    include_inferred:
        If True, INFERRED values are treated as comparable.
        Default is False — INFERRED is excluded.
    compare_mixed_evidence:
        If True, allows comparison between a VERIFIED set-value and an
        EMPIRICAL measurement on the same dimension.  Default is False —
        mixed evidence types are epistemically incompatible and are skipped.
    restrict_to:
        Optional list of dimension IDs to restrict the comparison.
        If None, all eight dimensions are considered.

    Returns
    -------
    ComparisonResult with per-dimension breakdown and aggregate score.
    """
    result = ComparisonResult(
        impl_id_a=record_a.impl_id,
        impl_id_b=record_b.impl_id,
        include_inferred=include_inferred,
    )

    dim_ids = restrict_to if restrict_to is not None else list(DIMENSIONS.keys())

    for dim_id in dim_ids:
        if dim_id not in DIMENSIONS:
            continue

        ann_a = record_a.get(dim_id)
        ann_b = record_b.get(dim_id)

        # Determine comparability (evidence level check)
        a_ok = ann_a.is_comparable(include_inferred=include_inferred)
        b_ok = ann_b.is_comparable(include_inferred=include_inferred)

        if not a_ok or not b_ok:
            reasons = []
            for impl_id, ann in ((record_a.impl_id, ann_a), (record_b.impl_id, ann_b)):
                if not ann.is_comparable(include_inferred=include_inferred):
                    if (ann.level is EvidenceLevel.CONFLICTING
                            and ann.conflicting_values):
                        claims = " | ".join(
                            str(cv.get("value", "?"))
                            for cv in ann.conflicting_values
                        )
                        reasons.append(
                            f"{impl_id}=CONFLICTING [{claims}]"
                        )
                    else:
                        reasons.append(f"{impl_id}={ann.level.value}")
            result.dimensions.append(DimensionComparison(
                dimension_id=dim_id,
                value_a=ann_a.value,
                value_b=ann_b.value,
                level_a=ann_a.level,
                level_b=ann_b.level,
                similarity=None,
                skipped_reason=", ".join(reasons),
            ))
            continue

        # Compute similarity — may return None for type-mismatched values
        sim = _dim_similarity(
            dim_id, ann_a, ann_b,
            compare_mixed_evidence=compare_mixed_evidence,
        )

        if sim is None:
            # Type mismatch: one side is EMPIRICAL, other is structural
            a_type = "EMPIRICAL_measurement" if isinstance(ann_a.value, EmpiricalMeasurement) else ann_a.level.value
            b_type = "EMPIRICAL_measurement" if isinstance(ann_b.value, EmpiricalMeasurement) else ann_b.level.value
            result.dimensions.append(DimensionComparison(
                dimension_id=dim_id,
                value_a=ann_a.value,
                value_b=ann_b.value,
                level_a=ann_a.level,
                level_b=ann_b.level,
                similarity=None,
                skipped_reason=(
                    f"type mismatch: {record_a.impl_id}={a_type} vs "
                    f"{record_b.impl_id}={b_type}; "
                    f"use compare_mixed_evidence=True to attempt comparison"
                ),
            ))
        else:
            result.dimensions.append(DimensionComparison(
                dimension_id=dim_id,
                value_a=ann_a.value,
                value_b=ann_b.value,
                level_a=ann_a.level,
                level_b=ann_b.level,
                similarity=sim,
            ))

    return result


def compare_all_pairs(
    records,
    include_inferred: bool = False,
    compare_mixed_evidence: bool = False,
) -> List[ComparisonResult]:
    """Return ComparisonResult for every unique pair in an iterable of records."""
    recs = list(records)
    results: List[ComparisonResult] = []
    for i in range(len(recs)):
        for j in range(i + 1, len(recs)):
            results.append(compare(
                recs[i], recs[j],
                include_inferred=include_inferred,
                compare_mixed_evidence=compare_mixed_evidence,
            ))
    return results
