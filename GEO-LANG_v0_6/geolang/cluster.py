"""
cluster.py — Cluster derivation, labelling, centroid, and classification for GEO-LANG.

This module provides the data-layer primitives that underpin the
GEO-LANG_cluster_analysis.ipynb notebook.  It is intentionally free of
matplotlib/scipy dependencies so it can be imported in any context.

Workflow
--------
1.  Build a full distance matrix from a Corpus:
        dm = DistanceMatrix.from_corpus(corpus)

2.  Run average-linkage hierarchical clustering and cut at a threshold:
        tree = dm.linkage()                # scipy Z matrix
        clusters = cut_clusters(tree, dm.ids, cut_height=0.73)

3.  Profile each cluster — centroid features + discriminating terms:
        profiles = [ClusterProfile.build(c, corpus) for c in clusters]

4.  Classify a new FeatureRecord into the nearest cluster:
        assignment = classify(new_record, profiles, corpus)

5.  Export cluster definitions to JSON:
        export_cluster_definitions(profiles, path)

Mathematical basis
------------------
Cluster centroid for a SET dimension: the set of terms that appear in the
majority of cluster members (term_count >= ceil(|cluster| / 2)).

Discriminating terms: terms where the within-cluster Jaccard similarity
(average pairwise Jaccard across cluster members) differs most from the
across-cluster Jaccard.  High positive delta → term is shared inside the
cluster but rare outside.  High negative delta → term is absent inside but
common outside.

Classification: assign the new record to the cluster whose centroid
minimises the aggregate GEO-LANG distance (same metric as compare.py).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from .compare import compare_all_pairs
from .corpus import Corpus
from .embed import encode_record, distance as _geo_distance, EvidenceState
from .evidence import EvidenceLevel
from .model import DIMENSIONS, FeatureRecord
from .taxonomy import TAXONOMY


# ---------------------------------------------------------------------------
# DistanceMatrix
# ---------------------------------------------------------------------------

# Sentinel used in the internal matrix to mark a pair that produced no
# comparable dimensions.  It is never exposed to callers — from_corpus()
# raises IncompleteDistanceMatrix if any off-diagonal entry remains as this
# value after all comparisons have been processed.
_MISSING = float("nan")


class IncompleteDistanceMatrix(ValueError):
    """
    Raised by DistanceMatrix.from_corpus() when one or more implementation
    pairs produced no valid distance score.

    A missing distance cannot be silently substituted with zero (which would
    mean "identical") or any other arbitrary constant without introducing
    mathematical artefacts into the linkage tree.  The caller must decide how
    to handle incomparable pairs before clustering proceeds.
    """
    def __init__(self, missing_pairs: List[Tuple[str, str]]) -> None:
        self.missing_pairs = missing_pairs
        pairs_str = ", ".join(f"({a}, {b})" for a, b in missing_pairs[:5])
        ellipsis = f" … and {len(missing_pairs) - 5} more" if len(missing_pairs) > 5 else ""
        super().__init__(
            f"DistanceMatrix is incomplete: {len(missing_pairs)} pair(s) "
            f"produced no valid distance score and cannot be silently filled "
            f"with zero (zero = identical).  Pairs: {pairs_str}{ellipsis}.  "
            f"Inspect the corpus entries for these pairs and ensure at least "
            f"one shared PRESENT dimension exists."
        )


@dataclass
class DistanceMatrix:
    """
    Full n×n pairwise GEO-LANG distance matrix for a Corpus.

    Attributes
    ----------
    ids:
        Sorted list of impl_ids in the matrix.
    matrix:
        2-D list (n×n) of float distances.  matrix[i][j] = d(ids[i], ids[j]).
    """

    ids: List[str]
    matrix: List[List[float]]

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> "DistanceMatrix":
        """
        Compute the full pairwise distance matrix from a Corpus.

        Raises
        ------
        IncompleteDistanceMatrix
            If any implementation pair produces no valid distance score (i.e.
            they share no PRESENT dimensions).  Silently substituting zero
            would treat incomparable pairs as identical, corrupting the linkage
            tree.
        """
        ids = sorted(corpus.impl_ids)
        n = len(ids)
        idx = {iid: i for i, iid in enumerate(ids)}
        # Initialise with _MISSING sentinel — never zero — so we can detect
        # pairs that were skipped.
        mat: List[List[float]] = [[_MISSING] * n for _ in range(n)]
        # Diagonal is always zero (each implementation is identical to itself).
        for i in range(n):
            mat[i][i] = 0.0

        pairs = compare_all_pairs(corpus)
        for r in pairs:
            if r.score is None:
                continue
            i = idx.get(r.impl_id_a)
            j = idx.get(r.impl_id_b)
            if i is None or j is None:
                continue
            mat[i][j] = r.score
            mat[j][i] = r.score

        # Reject the matrix if any off-diagonal entry is still the sentinel.
        missing: List[Tuple[str, str]] = []
        for i in range(n):
            for j in range(i + 1, n):
                if math.isnan(mat[i][j]):
                    missing.append((ids[i], ids[j]))

        if missing:
            raise IncompleteDistanceMatrix(missing)

        return cls(ids=ids, matrix=mat)

    def condensed(self) -> List[float]:
        """Return upper-triangle condensed array for scipy linkage."""
        n = len(self.ids)
        return [
            self.matrix[i][j]
            for i in range(n)
            for j in range(i + 1, n)
        ]

    def get(self, id_a: str, id_b: str) -> float:
        idx = {iid: i for i, iid in enumerate(self.ids)}
        return self.matrix[idx[id_a]][idx[id_b]]

    def n(self) -> int:
        return len(self.ids)


# ---------------------------------------------------------------------------
# Linkage computation — scipy preferred, pure-Python fallback
# ---------------------------------------------------------------------------

def compute_linkage(condensed: List[float], n: int):
    """
    Average-linkage hierarchical clustering.

    Uses scipy.cluster.hierarchy.linkage when scipy is available (fast, exact).
    Falls back to a pure-Python implementation when scipy is not installed.

    Returns a linkage matrix Z as a list of [left, right, dist, count] rows,
    compatible with scipy's dendrogram and our cut_clusters().
    """
    try:
        import numpy as np
        from scipy.cluster.hierarchy import linkage as _sp_linkage
        import numpy as _np
        arr = _np.array(condensed, dtype=float)
        Z = _sp_linkage(arr, method="average")
        return Z.tolist()
    except ImportError:
        return _avg_linkage_pure(condensed, n)


def _avg_linkage_pure(condensed: List[float], n: int):
    """
    Pure-Python average-linkage.  O(n³) — only for small n (≤ 20).

    Builds a (2n-1)×(2n-1) distance matrix where rows/columns beyond n
    represent internal (merged) nodes.
    """
    max_nodes = 2 * n - 1
    # Full distance matrix, pre-allocated to max_nodes size
    mat = [[0.0] * max_nodes for _ in range(max_nodes)]
    k = 0
    for i in range(n):
        for j in range(i + 1, n):
            mat[i][j] = mat[j][i] = condensed[k]
            k += 1

    clusters: Dict[int, List[int]] = {i: [i] for i in range(n)}
    Z = []
    node_id = n

    for _ in range(n - 1):
        active = sorted(clusters.keys())
        best = (float("inf"), -1, -1)
        for a_idx in range(len(active)):
            for b_idx in range(a_idx + 1, len(active)):
                a, b = active[a_idx], active[b_idx]
                ca, cb = clusters[a], clusters[b]
                total = sum(mat[i][j] for i in ca for j in cb)
                avg = total / (len(ca) * len(cb))
                if avg < best[0]:
                    best = (avg, a, b)

        dist, a, b = best
        new_members = clusters[a] + clusters[b]
        Z.append([a, b, dist, len(new_members)])

        # Compute distances from new internal node to all remaining clusters
        for c in active:
            if c == a or c == b:
                continue
            cc = clusters[c]
            d_new = (
                sum(mat[i][j] for i in new_members for j in cc)
                / (len(new_members) * len(cc))
            )
            mat[node_id][c] = mat[c][node_id] = d_new

        clusters[node_id] = new_members
        del clusters[a]
        del clusters[b]
        node_id += 1

    return Z


# ---------------------------------------------------------------------------
# Cluster cutting
# ---------------------------------------------------------------------------

@dataclass
class RawCluster:
    """
    A cluster produced by cutting a linkage tree at a given height.

    Attributes
    ----------
    members:
        impl_ids of implementations in this cluster.
    merge_height:
        The linkage distance at which this cluster last merged.
    """
    members: List[str]
    merge_height: float


def cut_clusters(Z, ids: List[str], cut_height: float) -> List[RawCluster]:
    """
    Cut a linkage matrix at ``cut_height`` and return the resulting clusters.

    Works with either our pure-Python Z (list of lists) or scipy's ndarray.

    Parameters
    ----------
    Z:
        Linkage matrix — list/array of [left, right, dist, count].
    ids:
        Ordered list of leaf node labels (impl_ids).
    cut_height:
        Distance threshold.  Merges above this height are cut.
    """
    n = len(ids)
    # Map node_id → current cluster membership
    clusters: Dict[int, List[str]] = {i: [ids[i]] for i in range(n)}
    heights: Dict[int, float] = {i: 0.0 for i in range(n)}
    node_id = n

    for row in Z:
        left, right, dist = int(row[0]), int(row[1]), float(row[2])
        members = clusters[left] + clusters[right]
        clusters[node_id] = members
        heights[node_id] = dist
        node_id += 1

    # Find "active" clusters at cut_height: nodes that are not subsumed by a
    # merge above the threshold
    # Walk from root down; any internal node merged ABOVE cut_height is split.
    active_ids = set(range(n))  # start with all leaves

    for step_idx, row in enumerate(Z):
        left, right, dist = int(row[0]), int(row[1]), float(row[2])
        internal = n + step_idx
        if dist <= cut_height:
            # Merge is below threshold — absorb children into internal
            active_ids.discard(left)
            active_ids.discard(right)
            active_ids.add(internal)

    # Build RawCluster objects
    result = []
    for node in sorted(active_ids):
        members = clusters[node]
        h = heights[node]
        result.append(RawCluster(members=sorted(members), merge_height=h))

    return sorted(result, key=lambda c: -len(c.members))


# ---------------------------------------------------------------------------
# Centroid computation
# ---------------------------------------------------------------------------

def _majority_set(term_sets: List[FrozenSet[str]], threshold: float = 0.5) -> FrozenSet[str]:
    """
    Return the set of terms that appear in >= threshold fraction of term_sets.

    With threshold=0.5 this is the majority centroid.
    With threshold=1.0 this is the intersection.
    With threshold=0.0 this is the union.
    """
    if not term_sets:
        return frozenset()
    from collections import Counter
    counts: Counter = Counter()
    for s in term_sets:
        for t in s:
            counts[t] += 1
    n = len(term_sets)
    return frozenset(t for t, c in counts.items() if c / n >= threshold)


def _term_frequency(term_sets: List[FrozenSet[str]]) -> Dict[str, float]:
    """Return per-term frequency (0–1) across a list of frozensets."""
    if not term_sets:
        return {}
    from collections import Counter
    counts: Counter = Counter()
    for s in term_sets:
        for t in s:
            counts[t] += 1
    n = len(term_sets)
    return {t: c / n for t, c in counts.items()}


def _jaccard(a: FrozenSet[str], b: FrozenSet[str]) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


# ---------------------------------------------------------------------------
# ClusterProfile — the core data object
# ---------------------------------------------------------------------------

@dataclass
class ClusterProfile:
    """
    A named, characterised cluster with centroid features and discriminating terms.

    Attributes
    ----------
    cluster_id:
        Short slug, e.g. "C1_compiled_aot".
    label:
        Human-readable label derived from dominant execution model.
    members:
        impl_ids in this cluster.
    merge_height:
        Linkage height at which this cluster formed.
    centroid:
        Dict from dim_id → majority frozenset (terms appearing in ≥50% of members).
    term_frequencies:
        Dict from dim_id → {term: frequency} for all cluster members.
    discriminating_terms:
        Dict from dim_id → list of (term, delta_jaccard) sorted descending.
        delta_jaccard = within_cluster_freq − across_cluster_freq.
        Positive: term is diagnostic for this cluster.
        Negative: term is a "anti-marker" (present in others, absent here).
    """
    cluster_id: str
    label: str
    members: List[str]
    merge_height: float
    centroid: Dict[str, FrozenSet[str]]
    term_frequencies: Dict[str, Dict[str, float]]
    discriminating_terms: Dict[str, List[Tuple[str, float]]]

    @classmethod
    def build(
        cls,
        raw: RawCluster,
        corpus: Corpus,
        all_clusters: Optional[List[RawCluster]] = None,
        cluster_index: int = 0,
    ) -> "ClusterProfile":
        """
        Build a ClusterProfile from a RawCluster and the full corpus.

        Parameters
        ----------
        raw:
            The cluster to characterise.
        corpus:
            The full corpus (needed to access feature values).
        all_clusters:
            All sibling clusters — used to compute discriminating terms.
            If None, discriminating terms are skipped.
        cluster_index:
            Integer index used to generate the cluster_id slug.
        """
        members = raw.members

        # Gather per-dimension term sets for members.
        # Only include dimensions where the evidence state is PRESENT — skipping
        # UNKNOWN, NOT_APPLICABLE, and CONFLICTING so that "we don't know" is
        # never conflated with "the term is absent".
        # For graph-valued dimensions (F-COMPILATION, F-CONCURRENCY) we extract
        # BOTH nodes AND edges as terms (edges serialised as "src→dst") so that
        # structural information is not discarded.
        dim_term_sets: Dict[str, List[FrozenSet[str]]] = {d: [] for d in DIMENSIONS}
        exec_modes: List[str] = []
        _absent_levels = {
            EvidenceLevel.UNKNOWN,
            EvidenceLevel.NOT_APPLICABLE,
            EvidenceLevel.CONFLICTING,
        }

        for impl_id in members:
            rec = corpus.get(impl_id)
            if rec is None:
                continue
            for dim_id in DIMENSIONS:
                ann = rec.get(dim_id)
                # Skip dimensions where we lack evidence — do NOT append an
                # empty frozenset, which would dilute centroid frequencies.
                if ann.level in _absent_levels or ann.value is None:
                    continue
                v = ann.value
                if hasattr(v, "nodes") and hasattr(v, "edges"):
                    # Graph type (ConcurrencyGraph or similar): preserve both
                    # nodes and edges as distinct terms.
                    node_terms: FrozenSet[str] = frozenset(v.nodes)
                    edge_terms: FrozenSet[str] = frozenset(
                        f"{a}\u2192{b}" for a, b in v.edges
                    )
                    dim_term_sets[dim_id].append(node_terms | edge_terms)
                elif hasattr(v, "nodes"):
                    # Graph with nodes only
                    dim_term_sets[dim_id].append(frozenset(v.nodes))
                elif isinstance(v, (set, frozenset)):
                    dim_term_sets[dim_id].append(frozenset(v))
                elif isinstance(v, list):
                    dim_term_sets[dim_id].append(frozenset(v))
                elif isinstance(v, str):
                    dim_term_sets[dim_id].append(frozenset({v}))
                    if dim_id == "F-EXECUTION":
                        exec_modes.append(v)
                # Any other type: skip rather than append an empty set that
                # would silently reduce term frequencies.

        # Centroid: majority (≥50%) per dimension
        centroid = {
            dim_id: _majority_set(dim_term_sets[dim_id])
            for dim_id in DIMENSIONS
        }

        # Term frequencies within this cluster
        term_frequencies = {
            dim_id: _term_frequency(dim_term_sets[dim_id])
            for dim_id in DIMENSIONS
        }

        # Discriminating terms vs all other clusters combined.
        # Uses the same evidence-aware extraction logic as the member loop above.
        discriminating: Dict[str, List[Tuple[str, float]]] = {}
        if all_clusters:
            other_members = [
                m for c in all_clusters for m in c.members
                if m not in members
            ]
            other_dim_sets: Dict[str, List[FrozenSet[str]]] = {d: [] for d in DIMENSIONS}
            for impl_id in other_members:
                rec = corpus.get(impl_id)
                if rec is None:
                    continue
                for dim_id in DIMENSIONS:
                    ann = rec.get(dim_id)
                    if ann.level in _absent_levels or ann.value is None:
                        continue
                    v = ann.value
                    if hasattr(v, "nodes") and hasattr(v, "edges"):
                        other_dim_sets[dim_id].append(
                            frozenset(v.nodes) | frozenset(f"{a}\u2192{b}" for a, b in v.edges)
                        )
                    elif hasattr(v, "nodes"):
                        other_dim_sets[dim_id].append(frozenset(v.nodes))
                    elif isinstance(v, (set, frozenset)):
                        other_dim_sets[dim_id].append(frozenset(v))
                    elif isinstance(v, list):
                        other_dim_sets[dim_id].append(frozenset(v))
                    elif isinstance(v, str):
                        other_dim_sets[dim_id].append(frozenset({v}))

            for dim_id in DIMENSIONS:
                in_freq = term_frequencies[dim_id]
                out_freq = _term_frequency(other_dim_sets[dim_id])

                # All terms that appear in either side
                all_terms = set(in_freq) | set(out_freq)
                deltas = []
                for term in all_terms:
                    delta = in_freq.get(term, 0.0) - out_freq.get(term, 0.0)
                    deltas.append((term, round(delta, 4)))

                # Sort by absolute delta descending
                deltas.sort(key=lambda x: -abs(x[1]))
                discriminating[dim_id] = deltas[:10]  # top-10 per dim

        # Auto-label from dominant execution model
        exec_label = _infer_label(exec_modes, centroid)
        cluster_id = f"C{cluster_index + 1}_{exec_label.lower().replace(' ', '_').replace('/', '_')}"

        return cls(
            cluster_id=cluster_id,
            label=exec_label,
            members=members,
            merge_height=raw.merge_height,
            centroid=centroid,
            term_frequencies=term_frequencies,
            discriminating_terms=discriminating,
        )

    def to_dict(self) -> dict:
        return {
            "cluster_id": self.cluster_id,
            "label": self.label,
            "members": self.members,
            "merge_height": round(self.merge_height, 6),
            "centroid": {
                dim_id: sorted(terms)
                for dim_id, terms in self.centroid.items()
            },
            "discriminating_terms": {
                dim_id: [{"term": t, "delta": d} for t, d in pairs]
                for dim_id, pairs in self.discriminating_terms.items()
            },
        }


def _infer_label(exec_modes: List[str], centroid: Dict[str, FrozenSet[str]]) -> str:
    """Derive a short human label from execution modes and paradigm centroid."""
    exec_map = {
        "ahead_of_time_compiler":    "AOT Compiled",
        "bytecode_interpreter":      "Bytecode / VM",
        "WAM_bytecode_interpreter":  "Logic / WAM",
        "JIT_compiler":              "JIT Compiled",
        "hybrid_AOT_JIT":            "Hybrid AOT+JIT",
        "tree_walking_interpreter":  "Tree-walking Interp",
        "transpiler":                "Transpiler",
    }
    if exec_modes:
        from collections import Counter
        most_common = Counter(exec_modes).most_common(1)[0][0]
        if most_common in exec_map:
            return exec_map[most_common]

    # Fall back to paradigm centroid
    pars = centroid.get("F-PARADIGM", frozenset())
    if "logic" in pars or "proof_assistant" in pars:
        return "Logic / Proof"
    if "purely_functional" in pars or "lazy" in pars:
        return "Purely Functional"
    if "concurrent" in pars or "actors" in pars:
        return "Concurrent / Actor"
    return "Mixed"


# ---------------------------------------------------------------------------
# Classification of a new FeatureRecord
# ---------------------------------------------------------------------------

@dataclass
class ClusterAssignment:
    """
    Result of classifying a new FeatureRecord into the cluster space.

    Attributes
    ----------
    mean_distance_to_members:
        Average GEO-LANG distance from the new record to all members of the
        assigned cluster (average-linkage rule — consistent with how the
        clusters were built).  This is NOT the distance to a mathematical
        centroid vector; it is the mean distance to individual members.
    """
    impl_id: str
    assigned_cluster_id: str
    assigned_label: str
    mean_distance_to_members: float
    runner_up_cluster_id: Optional[str]
    runner_up_distance: float
    confidence_gap: float            # distance_runner_up − mean_distance_to_members
    per_cluster_distances: Dict[str, float]


def classify(
    record: FeatureRecord,
    profiles: List[ClusterProfile],
    corpus: Corpus,
) -> ClusterAssignment:
    """
    Classify a FeatureRecord into the nearest ClusterProfile.

    Distance from the new record to a cluster is computed as the mean
    GEO-LANG distance from the new record to all existing cluster members.
    This is the "average linkage" classification rule — consistent with how
    the clusters were built.

    Parameters
    ----------
    record:
        The new FeatureRecord to classify.
    profiles:
        List of ClusterProfile objects from build().
    corpus:
        The original corpus (used to retrieve member records for distance).
    """
    per_cluster: Dict[str, float] = {}

    for profile in profiles:
        dists = []
        for member_id in profile.members:
            member = corpus.get(member_id)
            if member is None:
                continue
            # Use GEO-LANG aggregate distance via embed
            from .taxonomy import get_vocabulary_for_dimension
            shared_vocabs = {d: get_vocabulary_for_dimension(d) for d in DIMENSIONS}
            enc_new = encode_record(record, vocabularies=shared_vocabs)
            enc_mem = encode_record(member, vocabularies=shared_vocabs)
            d = _geo_distance(enc_new, enc_mem)
            if d is not None:
                dists.append(d)
        per_cluster[profile.cluster_id] = (
            sum(dists) / len(dists) if dists else float("inf")
        )

    sorted_clusters = sorted(per_cluster.items(), key=lambda x: x[1])
    best_id, best_dist = sorted_clusters[0]
    runner_id, runner_dist = sorted_clusters[1] if len(sorted_clusters) > 1 else (None, float("inf"))

    best_profile = next(p for p in profiles if p.cluster_id == best_id)

    return ClusterAssignment(
        impl_id=record.impl_id,
        assigned_cluster_id=best_id,
        assigned_label=best_profile.label,
        mean_distance_to_members=round(best_dist, 6),
        runner_up_cluster_id=runner_id,
        runner_up_distance=round(runner_dist, 6),
        confidence_gap=round(runner_dist - best_dist, 6),
        per_cluster_distances={k: round(v, 6) for k, v in per_cluster.items()},
    )


# ---------------------------------------------------------------------------
# Export / import cluster definitions
# ---------------------------------------------------------------------------

def export_cluster_definitions(profiles: List[ClusterProfile], path: Path | str) -> None:
    """Write cluster definitions to JSON for use by the nomenclature builder and future classifiers."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "geolang_version": "0.8",
        "description": (
            "GEO-LANG cluster definitions — derived by average-linkage "
            "hierarchical clustering of the pilot corpus pairwise distance matrix."
        ),
        "clusters": [p.to_dict() for p in profiles],
    }
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=False)


def load_cluster_definitions(path: Path | str) -> List[dict]:
    """Load cluster definitions from JSON."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as fh:
        d = json.load(fh)
    return d["clusters"]


# ---------------------------------------------------------------------------
# stable_clusters() — topology-change detector
# ---------------------------------------------------------------------------

@dataclass
class ClusterEvent:
    """
    A topology change event detected by stable_clusters().

    Attributes
    ----------
    event_type:
        "SPLIT"  — one cluster from the reference run became two or more.
        "MERGE"  — two or more clusters from the reference run became one.
        "NEW"    — a new singleton cluster appeared that has no reference match
                   (only possible if cut_height produces more clusters).
        "STABLE" — no structural change; members may differ by additions only.
    old_clusters:
        cluster_ids from the reference run involved in this event.
    new_clusters:
        cluster_ids from the current run involved in this event.
    added_members:
        impl_ids present in the current run but not the reference run.
    description:
        Human-readable one-line summary.
    """
    event_type: str            # "SPLIT" | "MERGE" | "NEW" | "STABLE"
    old_clusters: List[str]
    new_clusters: List[str]
    added_members: List[str]
    description: str


@dataclass
class StabilityReport:
    """
    Full report comparing a reference cluster run to a new one.

    Produced by stable_clusters().  Print it or inspect .events for
    programmatic use.

    Attributes
    ----------
    is_stable:
        True if the cluster topology is unchanged (only new members absorbed
        into existing clusters without causing splits or merges).
    n_ref:
        Number of clusters in the reference run.
    n_new:
        Number of clusters in the new run.
    events:
        One ClusterEvent per changed cluster.  Empty when is_stable is True.
    added_impls:
        impl_ids present in the new corpus but not the reference.
    cut_height:
        The cut threshold used for both runs.
    summary:
        Single-line human-readable verdict.
    """
    is_stable: bool
    n_ref: int
    n_new: int
    events: List[ClusterEvent]
    added_impls: List[str]
    cut_height: float
    summary: str

    def __str__(self) -> str:
        lines = [
            f"StabilityReport  cut={self.cut_height}  "
            f"ref={self.n_ref} clusters → new={self.n_new} clusters  "
            f"{'✓ STABLE' if self.is_stable else '⚠ TOPOLOGY CHANGED'}",
        ]
        if self.added_impls:
            lines.append(f"  New implementations: {self.added_impls}")
        for ev in self.events:
            lines.append(f"  [{ev.event_type}] {ev.description}")
        return "\n".join(lines)


def stable_clusters(
    ref_corpus: Corpus,
    new_corpus: Corpus,
    cut_height: float = 0.73,
) -> StabilityReport:
    """
    Detect cluster topology changes after adding new implementations.

    Runs average-linkage hierarchical clustering on BOTH corpora at
    ``cut_height`` and compares the resulting cluster partitions.  Reports
    whether the topology is stable (new implementations slot into existing
    clusters without causing splits or merges) or whether a structural
    change occurred.

    Algorithm
    ---------
    1. Build distance matrices and linkage for both corpora.
    2. Cut both at ``cut_height`` to get reference and new partitions.
    3. For every reference cluster R, find the new cluster(s) N that contain
       its members:
         - If all R members are in a single N: STABLE (or NEW_MEMBER_ABSORBED).
         - If R members are spread across two+ N clusters: SPLIT.
    4. For every new cluster N, check if it contains members from two+ R
       clusters: MERGE.
    5. Any N cluster containing only new implementations (not in ref): NEW.

    Parameters
    ----------
    ref_corpus:
        The corpus before the new implementations were added.
    new_corpus:
        The expanded corpus (must be a superset of ref_corpus by impl_id).
    cut_height:
        Distance threshold for cutting both linkage trees.

    Returns
    -------
    StabilityReport describing whether the topology changed and how.

    Usage
    -----
    ::

        from geolang.cluster import stable_clusters
        from geolang.corpus import Corpus

        ref  = Corpus.load('data/pilot_corpus_v1.json')   # 10 impls
        new  = Corpus.load('data/pilot_corpus.json')       # 11 impls (+ V8)
        report = stable_clusters(ref, new, cut_height=0.73)
        print(report)
    """
    # ── Build both distance matrices and linkage ──────────────────────────────
    dm_ref = DistanceMatrix.from_corpus(ref_corpus)
    dm_new = DistanceMatrix.from_corpus(new_corpus)

    Z_ref = compute_linkage(dm_ref.condensed(), dm_ref.n())
    Z_new = compute_linkage(dm_new.condensed(), dm_new.n())

    clusters_ref = cut_clusters(Z_ref, dm_ref.ids, cut_height=cut_height)
    clusters_new = cut_clusters(Z_new, dm_new.ids, cut_height=cut_height)

    # ── Identify added implementations ───────────────────────────────────────
    ref_ids = set(dm_ref.ids)
    new_ids = set(dm_new.ids)
    added_impls = sorted(new_ids - ref_ids)

    # ── Build lookup: impl_id → cluster_id for each run ──────────────────────
    def _membership(clusters: List[RawCluster]) -> Dict[str, int]:
        """impl_id → cluster index"""
        result = {}
        for i, c in enumerate(clusters):
            for m in c.members:
                result[m] = i
        return result

    mem_ref = _membership(clusters_ref)
    mem_new = _membership(clusters_new)

    # ── Compare partitions ───────────────────────────────────────────────────
    events: List[ClusterEvent] = []

    # Check each reference cluster for splits
    for r_idx, rc in enumerate(clusters_ref):
        ref_members = [m for m in rc.members]
        # Where do the reference members land in the new partition?
        new_indices = set(mem_new[m] for m in ref_members if m in mem_new)

        if len(new_indices) == 1:
            # All reference members landed in one new cluster — stable or absorbed
            n_idx = list(new_indices)[0]
            new_cluster = clusters_new[n_idx]
            absorbed = [m for m in new_cluster.members if m in added_impls]
            if absorbed:
                events.append(ClusterEvent(
                    event_type="STABLE",
                    old_clusters=[f"ref_C{r_idx+1}({rc.members})"],
                    new_clusters=[f"new_C{n_idx+1}({new_cluster.members})"],
                    added_members=absorbed,
                    description=(
                        f"Cluster {{{', '.join(ref_members)}}} absorbed "
                        f"{{{', '.join(absorbed)}}} — topology unchanged."
                    ),
                ))
        elif len(new_indices) > 1:
            # Reference cluster members spread across multiple new clusters → SPLIT
            involved_new = [
                f"new_C{ni+1}({clusters_new[ni].members})"
                for ni in sorted(new_indices)
            ]
            events.append(ClusterEvent(
                event_type="SPLIT",
                old_clusters=[f"ref_C{r_idx+1}({ref_members})"],
                new_clusters=involved_new,
                added_members=[m for m in added_impls
                               if any(m in clusters_new[ni].members
                                      for ni in new_indices)],
                description=(
                    f"⚠ SPLIT: {{{', '.join(ref_members)}}} split into "
                    f"{len(new_indices)} clusters after adding "
                    f"{{{', '.join(added_impls)}}}."
                ),
            ))

    # Check each new cluster for merges (members from 2+ reference clusters)
    for n_idx, nc in enumerate(clusters_new):
        old_indices = set(
            mem_ref[m] for m in nc.members if m in mem_ref
        )
        if len(old_indices) > 1:
            involved_ref = [
                f"ref_C{ri+1}({clusters_ref[ri].members})"
                for ri in sorted(old_indices)
            ]
            events.append(ClusterEvent(
                event_type="MERGE",
                old_clusters=involved_ref,
                new_clusters=[f"new_C{n_idx+1}({nc.members})"],
                added_members=[m for m in nc.members if m in added_impls],
                description=(
                    f"⚠ MERGE: {len(old_indices)} reference clusters merged "
                    f"into {{{', '.join(nc.members)}}}."
                ),
            ))

    # Check for genuinely new clusters (contain ONLY new implementations)
    for n_idx, nc in enumerate(clusters_new):
        if all(m in added_impls for m in nc.members):
            events.append(ClusterEvent(
                event_type="NEW",
                old_clusters=[],
                new_clusters=[f"new_C{n_idx+1}({nc.members})"],
                added_members=list(nc.members),
                description=(
                    f"NEW cluster formed from new implementations only: "
                    f"{{{', '.join(nc.members)}}}."
                ),
            ))

    # ── Determine overall stability ───────────────────────────────────────────
    # A NEW cluster is a topology change: a cluster boundary that did not exist
    # in the reference partition has emerged.  It is not safe to call the result
    # "stable" when the number of clusters has changed, even if no existing
    # cluster was split or merged.
    structural_changes = [e for e in events if e.event_type in ("SPLIT", "MERGE", "NEW")]
    is_stable = len(structural_changes) == 0

    if is_stable:
        if added_impls:
            summary = (
                f"✓ STABLE — {len(added_impls)} new implementation(s) "
                f"({', '.join(added_impls)}) absorbed into existing clusters "
                f"without topology change.  {len(clusters_ref)} → "
                f"{len(clusters_new)} clusters."
            )
        else:
            summary = "✓ STABLE — no changes detected."
    else:
        n_splits = sum(1 for e in structural_changes if e.event_type == "SPLIT")
        n_merges = sum(1 for e in structural_changes if e.event_type == "MERGE")
        n_new    = sum(1 for e in structural_changes if e.event_type == "NEW")
        parts = []
        if n_splits:
            parts.append(f"{n_splits} split(s)")
        if n_merges:
            parts.append(f"{n_merges} merge(s)")
        if n_new:
            parts.append(f"{n_new} new cluster(s)")
        summary = (
            f"⚠ TOPOLOGY CHANGED — {' and '.join(parts)} detected after "
            f"adding {{{', '.join(added_impls)}}}.  "
            f"Review cluster definitions."
        )

    return StabilityReport(
        is_stable=is_stable,
        n_ref=len(clusters_ref),
        n_new=len(clusters_new),
        events=events,
        added_impls=added_impls,
        cut_height=cut_height,
        summary=summary,
    )
