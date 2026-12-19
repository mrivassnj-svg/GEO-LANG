"""
compare.py -- Scoped pairwise comparison for GEO-LANG v0.7.6.

Design rules
------------
1. INFERRED values are excluded from default comparisons.
2. UNKNOWN / NOT_APPLICABLE / CONFLICTING values are never compared.
3. Comparison is symmetric and operates only on the intersection of
   comparable dimensions between two records.
4. The result carries both a numeric score and a per-dimension breakdown
   so that the user can inspect exactly what was matched or not.

Similarity operators (v0.7.3)
------------------------------
Each dimension's MathRepr governs the operator used:

  SET / SET_OR_RELATION
      Jaccard index: |A ∩ B| / |A ∪ B| over canonical term sets.

  CATEGORICAL (F-EXECUTION)
      Exact match: 1.0 if equal, 0.0 otherwise.

  DIRECTED_GRAPH (F-COMPILATION)
      0.5 × Jaccard(nodes) + 0.5 × Jaccard(edges).
      Captures both pipeline vocabulary and topology.

  GRAPH (F-CONCURRENCY) -- v0.7.6 exact operator
      Normalised GED (symmetric-difference formula):
        d_GRAPH = (|N_A △ N_B| + |E_A △ E_B|) / (|N_A| + |N_B| + |E_A| + |E_B|)
      Backward-compatible with flat frozensets (treated as nodes-only graphs;
      GED degenerates to Jaccard distance on node sets in that case).
      See ConcurrencyGraph in model.py and specs/phase_IV_component_spaces.md §6.

  RELATION (F-INTEROP, F-TYPING, F-MEMORY)
      Jaccard on element sets.
      NOTE: Relational operators (Jaccard on pairs) are planned for v0.8 when
      corpus entries carry explicit relation structure.

  SEMANTIC (F-CONTROL) -- v0.7 approximation
      Jaccard on element sets (flat).
      NOTE: A structural semantic operator (lattice-based) is planned for v0.8.

  EMPIRICAL measurements
      Normalised angular distance: s_d = 1 - arccos(cosine) / π.
      When both measurements declare a domain, only domain metrics are compared
      (see EmpiricalMeasurement.domain in model.py and Fix 3 / v0.7.3).
      Mismatched declared domains return None (epistemically incompatible).
      This is a proven metric on the unit sphere (Ghojogh et al. 2021).

Aggregate distance D(A, B; Omega)
----------------------------------
Per-dimension helpers (_jaccard_sets, _jaccard_graphs, _angular_distance,
_dim_similarity) return a *similarity* s_d ∈ [0, 1] where 1 means identical.

The aggregate score property converts to *distance*:

    D = Σ w_d (1 - s_d) / Σ w_d   over comparable dimensions

This is the quantity described in specs/phase_V_missing_data_counterexamples.md
§4 (Definition 4.1).  s_d = 1 → d_i = 0 (identical); s_d = 0 → d_i = 1 (orthogonal).

The DimensionComparison.similarity field retains the raw similarity value.
DimensionComparison.distance is the derived (1 - similarity) value.

The aggregate is None when no dimensions are comparable (never 0).
The comparison always returns a (D, C) pair: score (D) + coverage (C).
Coverage uses the declared Omega (restrict_to if given, else all 8 dimensions)
as the denominator -- not just the active subset.

embed.py cross-validation
--------------------------
distance() in embed.py uses identical operators to this module for all
structural (non-EMPIRICAL) dimensions.  The invariant D_comparison ==
D_embedding is enforced by INV-13 (tests/test_invariants.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import math
import warnings

from .evidence import Annotated, EvidenceLevel
from .model import (
    DIMENSIONS,
    ConcurrencyGraph,
    EmpiricalMeasurement,
    FeatureRecord,
    MathRepr,
    PipelineGraph,
)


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
    similarity: Optional[float]   # raw s_d ∈ [0,1]; None if not comparable
    skipped_reason: Optional[str] = None

    @property
    def distance(self) -> Optional[float]:
        """Per-dimension distance d_i = 1 - similarity.  None if not comparable."""
        if self.similarity is None:
            return None
        return 1.0 - self.similarity

    def __str__(self) -> str:
        if self.similarity is None:
            return (
                f"  {self.dimension_id:<18}  SKIPPED  ({self.skipped_reason})"
            )
        return (
            f"  {self.dimension_id:<18}  sim={self.similarity:.3f}"
            f"  dist={self.distance:.3f}"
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
    weights: Optional[Dict[str, float]] = None   # None -> equal weighting
    restrict_to: Optional[List[str]] = None      # declared Omega; None -> all 8 dims

    @property
    def compared_dimensions(self) -> List[DimensionComparison]:
        return [d for d in self.dimensions if d.similarity is not None]

    @property
    def skipped_dimensions(self) -> List[DimensionComparison]:
        return [d for d in self.dimensions if d.similarity is None]

    @property
    def score(self) -> Optional[float]:
        """
        Architectural distance D(A, B; Omega).

        D = Σ w_d (1 - s_d) / Σ w_d   over comparable dimensions

        where s_d is the per-dimension similarity from DimensionComparison.similarity.
        This converts: s_d=1.0 (identical) → d_i=0.0; s_d=0.0 (orthogonal) → d_i=1.0.

        When ``weights`` is None (the default) all compared dimensions
        contribute equally.  Equal weighting is a first-order approximation;
        sensitivity analysis is planned for Phase V.

        Returns None when no dimensions are comparable (never 0).

        Must always be reported alongside ``coverage``.
        D=0.0 with C=0.2 is not equivalent to D=0.0 with C=1.0.
        See specs/phase_V_missing_data_counterexamples.md §4.
        """
        c = self.compared_dimensions
        if not c:
            return None
        if self.weights is None:
            # Equal-weight mean of per-dimension distances (1 - similarity)
            return sum(1.0 - d.similarity for d in c) / len(c)
        # Weighted mean: dimensions absent from weights dict default to 1.0
        total_w = sum(self.weights.get(d.dimension_id, 1.0) for d in c)
        if total_w == 0.0:
            return None
        return sum(
            (1.0 - d.similarity) * self.weights.get(d.dimension_id, 1.0) for d in c
        ) / total_w

    @property
    def coverage(self) -> float:
        """
        Evidence coverage C(A, B; Omega).

        C = active_weight / total_omega_weight

        The denominator is the total weight of the *declared* comparison domain
        Omega (restrict_to if given, else all 8 dimensions).  The numerator
        is the weight of the subset of Omega that was actually comparable.

        C = 1.0  all dimensions in Omega were active on both sides.
        C = 0.0  no dimensions were comparable (score will be None).

        Using restrict_to as the denominator matters: a restrict_to={F-PARADIGM}
        comparison with C=1.0 means 100% of the *requested* domain was covered,
        not 12.5% of the full 8-dimension space.

        See specs/phase_V_missing_data_counterexamples.md §4 (Definition 4.2).
        """
        # Declared domain: restrict_to if given, else all canonical dimensions
        omega = self.restrict_to if self.restrict_to is not None else list(DIMENSIONS.keys())
        if not omega:
            return 0.0
        def _w(dim_id: str) -> float:
            return self.weights.get(dim_id, 1.0) if self.weights else 1.0
        total_w = sum(_w(d) for d in omega)
        if total_w == 0.0:
            return 0.0
        active_w = sum(
            _w(d.dimension_id)
            for d in self.compared_dimensions
            if d.dimension_id in omega
        )
        return active_w / total_w

    def print_report(self) -> None:
        a, b = self.impl_id_a, self.impl_id_b
        score_str = f"{self.score:.4f}" if self.score is not None else "N/A"
        inferred_str = "included" if self.include_inferred else "excluded"
        weight_str = "equal" if self.weights is None else "weighted"
        omega_str = f"restrict={self.restrict_to}" if self.restrict_to else "all dims"
        omega_size = len(self.restrict_to) if self.restrict_to else len(DIMENSIONS)
        print(f"=== Comparison: {a}  vs  {b} ===")
        print(f"    Distance (D)  : {score_str}  (INFERRED {inferred_str}, {weight_str}, {omega_str})")
        print(f"    Coverage (C)  : {self.coverage:.3f}  ({len(self.compared_dimensions)}/{omega_size} dims active)")
        print()
        for dc in self.dimensions:
            w = "" if self.weights is None else f"  w={self.weights.get(dc.dimension_id, 1.0):.2f}"
            print(str(dc) + w)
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


def _ged_undirected(a: ConcurrencyGraph, b: ConcurrencyGraph) -> float:
    """
    DEPRECATED name retained for backward compatibility.
    Calls _jaccard_graph(a, b).  Use _jaccard_graph directly.
    """
    return _jaccard_graph(a, b)


def _jaccard_graph(a: ConcurrencyGraph, b: ConcurrencyGraph) -> float:
    """
    Jaccard similarity over the combined node-and-edge universe for F-CONCURRENCY.

    Formula
    -------
        set(G) = N_G ∪ E_G   where E_G is the set of frozenset({u,v}) edges
        d_GRAPH(G_A, G_B) = 1 − Jaccard(set(G_A), set(G_B))
                          = 1 − |set(G_A) ∩ set(G_B)| / |set(G_A) ∪ set(G_B)|

    Design rationale (v0.7.8, selected from three alternatives)
    ------------------------------------------------------------
    Three candidate formulas were formally evaluated against M1–M4:

    1. Pair-normalised GED (v0.7.6–7.7):
       d = (|N_A △ N_B| + |E_A △ E_B|) / (|N_A|+|N_B|+|E_A|+|E_B|)
       Result: M4 VIOLATED (counterexample in specs/phase_V_metric_proof.md §7.1).
       Dropped: not a metric; selection criterion requires mathematical soundness.

    2. Unnormalised GED:
       d = |N_A △ N_B| + |E_A △ E_B|   ∈ [0, ∞)
       Result: M1–M4 all hold (true metric).
       Dropped: output is a raw integer, not in [0,1]; incompatible with the
       weighted average in compare.py which requires all d_i ∈ [0,1].

    3. Jaccard over combined node+edge universe (this formula):
       Result: M1–M4 all hold (true metric). ✓
       Consistent with F-PARADIGM, F-TYPING, F-COMPILATION operators
       which also use set Jaccard.  Output ∈ [0,1].  O(|N|+|E|) computation.

    Selection: Alternative 3 is chosen because it is a proven metric,
    produces interpretable [0,1] output, and is architecturally consistent
    with the other set-valued dimensions in the GEO-LANG product space.

    Metric properties (proved)
    --------------------------
    Jaccard distance d(A,B) = 1 − |A∩B|/|A∪B| is a metric on finite sets
    (Levandowsky & Winter 1971).  Applied here to the combined set representation
    set(G) = N_G ∪ E_G:

    M1 Non-negativity:  |A∩B| ≤ |A∪B|, so 1−Jaccard ≥ 0.  ✓
    M2 Identity:        set(G_A) = set(G_B) ⟺ N_A=N_B and E_A=E_B ⟺ G_A=G_B.
                        d=0 ⟺ |A∩B|=|A∪B| ⟺ A=B.  ✓
    M3 Symmetry:        A∩B = B∩A and A∪B = B∪A.  ✓
    M4 Triangle ineq.:  Jaccard metric on finite sets satisfies M4
                        (follows from the triangle inequality for the symmetric
                        difference metric and the sub-additivity of Jaccard).  ✓

    Both empty → similarity 1.0 (vacuously identical).
    Backward compat: flat-frozenset values (v0.6 corpus) are pre-converted to
    nodes-only ConcurrencyGraphs by the caller; they produce the same result
    as before since set(G) = N_G when E_G = ∅.

    See specs/phase_V_metric_proof.md §7.2 for the full proof.

    Returns a *similarity* s = 1 - d_GRAPH ∈ [0,1] for the _dim_similarity contract.
    """
    set_a: FrozenSet = a.nodes | a.edges
    set_b: FrozenSet = b.nodes | b.edges
    if not set_a and not set_b:
        return 1.0  # Both empty — vacuously identical.
    inter = len(set_a & set_b)
    union = len(set_a | set_b)
    return inter / union  # Jaccard similarity = 1 - d_GRAPH


def _angular_distance(
    a: EmpiricalMeasurement,
    b: EmpiricalMeasurement,
    require_same_method: bool = False,
) -> Optional[float]:
    """
    Normalised angular distance between two EmpiricalMeasurements.

    d_angular(x, y) = arccos(cosine(x, y)) / pi  in [0, 1]

    This is a proper metric for non-zero real vectors (Proposition 1 of
    Ghojogh et al. 2021; also follows from the triangle inequality for arccosine
    on the unit sphere after L2-normalisation).

    Properties:
      - d(x, x) = 0  (arccos(1) = 0)
      - d(x, y) = d(y, x)  (cosine is symmetric)
      - triangle inequality: holds on the unit sphere (geodesic distance)
      - d(x, y) = 1  only when vectors are anti-parallel (arccos(-1) = pi)

    Uses log-normalisation before computing cosine to handle metrics spanning
    different orders of magnitude.  Zero-vector handling: two zero vectors
    are identical (d=0); a zero vector vs a non-zero vector yields d=0.5
    (orthogonal by convention -- neither identical nor anti-parallel).

    Domain handling (Fix A / v0.7.4):
    When both measurements declare a domain, ALL coordinates in that domain must
    be present in both records.  If any coordinate is missing from either record,
    the function returns None.  This prevents the variable-domain problem: if
    missing coordinates were silently dropped, two different pairs could be
    compared over different subsets of the declared domain, violating the
    triangle inequality precondition.

    When only one (or neither) measurement has a domain, the comparison falls
    back to the intersection of available metric names (backward-compatible with
    pre-domain records).  This fallback is explicitly NON-METRIC — it may compare
    different pairs over different axes.  Results in this mode should not be used
    to assert triangle inequality.

    Unit compatibility (Fix D / v0.7.4):
    After establishing the shared axes, unit strings are compared for each metric.
    If both records carry a unit string for a metric and the units differ, return
    None.  Comparing latency_ms with latency_us without normalisation produces a
    geometrically meaningless vector.  If either unit is absent, the check is
    skipped (backward-compatible with records that do not carry a unit field).

    Method compatibility (v0.7.5):
    Cross-language empirical data inherently requires different measurement tools
    per language (e.g. GCC uses -ftime-report; CPython uses cProfile).  Different
    method strings therefore do NOT automatically indicate incompatibility; they
    are the expected condition for cross-implementation comparison.

    The ``require_same_method`` parameter (default False) enables strict mode for
    callers that have verified their measurement protocols are equivalent and want
    to enforce it.  When True, differing method strings cause a return of None.

    Default behaviour (require_same_method=False): method strings are not checked.
    This is the correct default for the pilot corpus and any corpus where methods
    are per-language-implementation descriptions of the same measurement intent.

    Returns None if no metrics overlap (not 0 -- that would be misleading).

    Note: returns a *similarity* value s = 1 - d_angular so that it fits the
    existing _dim_similarity contract (s=1 means identical, s=0 means maximally
    distant).  The score property in ComparisonResult converts s -> (1-s) = d.
    """
    # Determine comparison axes: declared domain takes priority over intersection.
    if a.domain is not None and b.domain is not None:
        if a.domain != b.domain:
            # Different declared domains are epistemically incompatible.
            # Return None rather than a misleading numeric value.
            return None
        # Require every coordinate in the declared domain to be present in both
        # records.  Filtering missing coordinates here would let two pairs using
        # the same domain be compared over different subsets, recreating the
        # variable-domain problem the domain feature was designed to solve.
        missing_a = [k for k in a.domain if k not in a.metrics]
        missing_b = [k for k in a.domain if k not in b.metrics]
        if missing_a or missing_b:
            return None
        shared = sorted(a.domain)
    else:
        # Fallback: intersection of available metric names (pre-domain records).
        # This fallback is EXPLICITLY NON-METRIC — different pairs may be compared
        # over different subsets of metrics, violating the triangle inequality
        # precondition.  It is retained for backward compatibility with pre-domain
        # EmpiricalMeasurement records but callers must not assert the triangle
        # inequality on results computed in this mode.
        shared = [k for k in a.metric_names() if k in b.metrics]
        if shared:
            warnings.warn(
                "angular_distance: falling back to metric intersection (non-metric mode). "
                "At least one EmpiricalMeasurement lacks a declared domain.  "
                "Triangle inequality cannot be asserted for this result.  "
                "Declare a domain on both measurements to obtain metric-valid output.",
                stacklevel=4,
            )
    if not shared:
        return None

    # Unit and method compatibility check (Fix D / v0.7.4; method extended v0.7.5):
    # Two metric slots with the same name but different units or incompatible
    # measurement methods produce a geometrically meaningless comparison.
    # Return None rather than a silently wrong number.
    #
    # Method compatibility rule (v0.7.5):
    # Identical measurement names do not guarantee commensurable values.
    # We require that method strings either match exactly, or that at least
    # one is absent (empty string) — backward-compatible with records that
    # do not carry a method field.  When method strings are present and
    # differ, the measurements are from different experimental protocols;
    # their numeric values may not lie in the same coordinate space.
    for k in shared:
        m_a = a.metrics[k]
        m_b = b.metrics[k]
        unit_a = m_a.get("unit", "")
        unit_b = m_b.get("unit", "")
        if unit_a and unit_b and unit_a != unit_b:
            return None
        if require_same_method:
            method_a = m_a.get("method", "")
            method_b = m_b.get("method", "")
            if method_a and method_b and method_a != method_b:
                return None

    def _safe_log(x: float) -> float:
        return math.log1p(abs(x)) * (1 if x >= 0 else -1)

    va = [_safe_log(a.metrics[k]["value"]) for k in shared]
    vb = [_safe_log(b.metrics[k]["value"]) for k in shared]

    mag_a = math.sqrt(sum(x * x for x in va))
    mag_b = math.sqrt(sum(x * x for x in vb))

    if mag_a == 0 and mag_b == 0:
        return 1.0   # Both zero -> identical
    if mag_a == 0 or mag_b == 0:
        return 0.5   # One zero -> orthogonal by convention

    cosine = sum(x * y for x, y in zip(va, vb)) / (mag_a * mag_b)
    # Clamp to [-1, 1] to guard against floating-point drift
    cosine = max(-1.0, min(1.0, cosine))
    angular_dist = math.acos(cosine) / math.pi  # in [0, 1]
    return 1.0 - angular_dist  # return as similarity for _dim_similarity contract


def _dim_similarity(
    dim_id: str,
    ann_a: Annotated,
    ann_b: Annotated,
    compare_mixed_evidence: bool = False,
) -> Optional[float]:
    """
    Compute per-dimension similarity s_d in [0, 1] between two annotated values.

    Returns 1.0 for identical values, 0.0 for maximally distinct.
    Returns None when value types are incompatible or values cannot be compared.

    The caller (ComparisonResult.score) converts s_d -> (1 - s_d) for distance.

    Operators used (see specs/phase_IV_component_spaces.md):
      SET / SET_OR_RELATION / RELATION / GRAPH / SEMANTIC
          s_d = Jaccard(S_a, S_b) = |S_a ∩ S_b| / |S_a ∪ S_b|
          d_i = 1 - Jaccard  (this is the canonical distance; proved to be a metric)
      DIRECTED_GRAPH (F-COMPILATION)
          s_d = 0.5*Jaccard(nodes) + 0.5*Jaccard(edges)
          d_i = 1 - s_d
      CATEGORICAL
          s_d = 1 if equal else 0  (discrete metric)
      EMPIRICAL
          s_d = 1 - d_angular  where d_angular = arccos(cosine) / pi
          d_angular is a metric on the unit sphere (proved)

    embed.py distance() uses the same operators so that D_comparison == D_embedding.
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

    # Both EMPIRICAL → angular distance (a proper metric)
    if a_empirical and b_empirical:
        return _angular_distance(va, vb)

    if dim.math_repr == MathRepr.CATEGORICAL:
        return 1.0 if va == vb else 0.0

    # F-COMPILATION uses PipelineGraph — node+edge Jaccard
    if dim_id == "F-COMPILATION":
        if isinstance(va, PipelineGraph) and isinstance(vb, PipelineGraph):
            return _jaccard_graphs(va, vb)
        # Fallback for legacy flat lists (before migration)
        return _jaccard_sets(va, vb)

    # F-CONCURRENCY: Jaccard over combined node+edge universe (v0.7.8).
    # See _jaccard_graph for the selection rationale and metric proof.
    # Flat frozensets (legacy v0.6) are coerced to nodes-only ConcurrencyGraphs.
    if dim_id == "F-CONCURRENCY":
        def _to_concurrency_graph(v: Any) -> ConcurrencyGraph:
            if isinstance(v, ConcurrencyGraph):
                return v
            return ConcurrencyGraph.from_list(v)

        return _jaccard_graph(_to_concurrency_graph(va), _to_concurrency_graph(vb))

    # F-CONTROL (Semantic), F-TYPING (Set/Relation),
    # F-MEMORY (Set/Relation), F-INTEROP (Relation): flat Jaccard approximation.
    # Richer relational/lattice operators are planned for v0.8.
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
    weights: Optional[Dict[str, float]] = None,
) -> ComparisonResult:
    """
    Compare two FeatureRecords across all (or a subset of) dimensions.

    Parameters
    ----------
    record_a, record_b:
        The two implementations to compare.
    include_inferred:
        If True, INFERRED values are treated as comparable.
        Default is False -- INFERRED is excluded.
    compare_mixed_evidence:
        If True, allows comparison between a VERIFIED set-value and an
        EMPIRICAL measurement on the same dimension.  Default is False --
        mixed evidence types are epistemically incompatible and are skipped.
    restrict_to:
        Optional list of dimension IDs to restrict the comparison.
        If None, all eight dimensions are considered.
    weights:
        Optional dict mapping dimension ID -> float weight for the aggregate
        score.  Dimensions absent from the dict default to weight 1.0.
        When None (default) all dimensions are weighted equally.
        Note: equal weighting is a first-order approximation -- see the
        module docstring and Phase V (phases/V/README.md) for the planned
        sensitivity analysis.

    Returns
    -------
    ComparisonResult with per-dimension breakdown and aggregate score.

    Raises
    ------
    ValueError
        If any weight is <= 0 (see embed.validate_weights).
    """
    from .embed import validate_weights as _validate_weights
    if weights is not None:
        _validate_weights(weights)

    result = ComparisonResult(
        impl_id_a=record_a.impl_id,
        impl_id_b=record_b.impl_id,
        include_inferred=include_inferred,
        weights=weights,
        restrict_to=restrict_to,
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
    weights: Optional[Dict[str, float]] = None,
) -> List[ComparisonResult]:
    """
    Return ComparisonResult for every unique pair in an iterable of records.

    Parameters
    ----------
    weights:
        Optional dimension weights forwarded to each ``compare()`` call.
        See ``compare()`` for details.  When None, equal weighting is used.
    """
    recs = list(records)
    results: List[ComparisonResult] = []
    for i in range(len(recs)):
        for j in range(i + 1, len(recs)):
            results.append(compare(
                recs[i], recs[j],
                include_inferred=include_inferred,
                compare_mixed_evidence=compare_mixed_evidence,
                weights=weights,
            ))
    return results
