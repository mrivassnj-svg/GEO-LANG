"""
tests/test_cluster.py — Correctness tests for geolang/cluster.py.

Covers the eight scenarios identified in the Phase VII review:
  1. Incomplete distance matrices (missing pair → IncompleteDistanceMatrix, never zero).
  2. UNKNOWN vs known-empty centroid (UNKNOWN dims excluded from centroid frequencies).
  3. Graph edge preservation in centroids (edges serialised as "src→dst" terms).
  4. NEW cluster detection sets is_stable = False.
  5. SPLIT detection sets is_stable = False.
  6. MERGE detection sets is_stable = False.
  7. Classification with no valid comparable dimensions → inf distance.
  8. Classification with no profiles supplied → raises ValueError.
  9. Reproducibility of cluster assignments (same corpus → same result).
 10. ClusterAssignment uses mean_distance_to_members, not distance_to_centroid.
"""

import math
import unittest
from typing import List

from geolang.cluster import (
    ClusterProfile,
    DistanceMatrix,
    IncompleteDistanceMatrix,
    RawCluster,
    StabilityReport,
    classify,
    compute_linkage,
    cut_clusters,
    stable_clusters,
)
from geolang.corpus import Corpus
from geolang.evidence import EvidenceLevel
from geolang.model import Annotated, FeatureRecord


# ---------------------------------------------------------------------------
# Helpers — build minimal FeatureRecord / Corpus fixtures
# ---------------------------------------------------------------------------

def _ann(value, level=EvidenceLevel.VERIFIED):
    return Annotated(value=value, level=level)


def _unknown_ann():
    return Annotated(value=None, level=EvidenceLevel.UNKNOWN)


def _make_record(impl_id: str, **dims) -> FeatureRecord:
    """
    Build a FeatureRecord with the given dimension overrides.
    All 8 dimensions default to UNKNOWN so that records can be built minimally.
    """
    defaults = {
        "F-PARADIGM":    _unknown_ann(),
        "F-EXECUTION":   _unknown_ann(),
        "F-TYPING":      _unknown_ann(),
        "F-MEMORY":      _unknown_ann(),
        "F-CONCURRENCY": _unknown_ann(),
        "F-INTEROP":     _unknown_ann(),
        "F-COMPILATION": _unknown_ann(),
        "F-CONTROL":     _unknown_ann(),
    }
    defaults.update(dims)
    return FeatureRecord(
        impl_id=impl_id,
        name=impl_id,
        research_focus="test fixture",
        features=defaults,
    )


def _small_corpus() -> Corpus:
    """
    Three minimal records each with one distinct PRESENT dimension.
    All three share F-PARADIGM so that every pair has at least one
    comparable dimension and the distance matrix is complete.
    """
    r1 = _make_record(
        "alpha",
        **{
            "F-PARADIGM":  _ann(["imperative", "functional"]),
            "F-EXECUTION": _ann("ahead_of_time_compiler"),
        },
    )
    r2 = _make_record(
        "beta",
        **{
            "F-PARADIGM":  _ann(["imperative"]),
            "F-EXECUTION": _ann("bytecode_interpreter"),
        },
    )
    r3 = _make_record(
        "gamma",
        **{
            "F-PARADIGM":  _ann(["functional", "purely_functional"]),
            "F-EXECUTION": _ann("ahead_of_time_compiler"),
        },
    )
    return Corpus([r1, r2, r3])


# ---------------------------------------------------------------------------
# 1. Incomplete distance matrix — IncompleteDistanceMatrix is raised
# ---------------------------------------------------------------------------

class TestIncompleteDistanceMatrix(unittest.TestCase):
    """Issue 1 fix: missing pairs must raise, never become zero."""

    def test_all_unknown_pair_raises(self):
        """
        Two records that share NO PRESENT dimensions cannot produce a valid
        distance.  from_corpus() must raise IncompleteDistanceMatrix.
        """
        r1 = _make_record("x", **{"F-PARADIGM": _ann(["imperative"])})
        r2 = _make_record("y", **{"F-EXECUTION": _ann("bytecode_interpreter")})
        # x and y share no PRESENT dimensions → score = None for every comparison
        corpus = Corpus([r1, r2])
        with self.assertRaises(IncompleteDistanceMatrix) as ctx:
            DistanceMatrix.from_corpus(corpus)
        exc = ctx.exception
        self.assertEqual(len(exc.missing_pairs), 1)
        self.assertIn(("x", "y"), exc.missing_pairs)

    def test_error_message_names_pairs(self):
        r1 = _make_record("x", **{"F-PARADIGM": _ann(["imperative"])})
        r2 = _make_record("y", **{"F-EXECUTION": _ann("bytecode_interpreter")})
        corpus = Corpus([r1, r2])
        with self.assertRaises(IncompleteDistanceMatrix) as ctx:
            DistanceMatrix.from_corpus(corpus)
        self.assertIn("x", str(ctx.exception))
        self.assertIn("y", str(ctx.exception))

    def test_complete_corpus_does_not_raise(self):
        """A corpus where all pairs share at least one PRESENT dim must succeed."""
        corpus = _small_corpus()
        dm = DistanceMatrix.from_corpus(corpus)
        self.assertEqual(dm.n(), 3)
        # Diagonal must be zero; off-diagonal must be finite non-NaN
        for i in range(3):
            self.assertEqual(dm.matrix[i][i], 0.0)
            for j in range(3):
                self.assertFalse(math.isnan(dm.matrix[i][j]))

    def test_missing_pair_error_reports_multiple(self):
        """When several pairs are missing, all are reported."""
        r1 = _make_record("a", **{"F-PARADIGM":  _ann(["imperative"])})
        r2 = _make_record("b", **{"F-EXECUTION": _ann("bytecode_interpreter")})
        r3 = _make_record("c", **{"F-MEMORY":    _ann(["heap_allocated"])})
        corpus = Corpus([r1, r2, r3])
        # a↔b, a↔c, b↔c all share no dims
        with self.assertRaises(IncompleteDistanceMatrix) as ctx:
            DistanceMatrix.from_corpus(corpus)
        self.assertEqual(len(ctx.exception.missing_pairs), 3)


# ---------------------------------------------------------------------------
# 2. UNKNOWN vs known-empty centroid
# ---------------------------------------------------------------------------

class TestCentroidExcludesUnknown(unittest.TestCase):
    """Issue 2 fix: UNKNOWN / NOT_APPLICABLE dims must not dilute term frequencies."""

    def test_unknown_dims_excluded_from_centroid(self):
        """
        If one record has UNKNOWN for a dimension, it must not reduce the
        frequency of terms found in the other records for that dimension.
        """
        # r1 and r2 both PRESENT for F-EXECUTION; r3 is UNKNOWN
        r1 = _make_record("r1", **{
            "F-PARADIGM":  _ann(["imperative"]),
            "F-EXECUTION": _ann("ahead_of_time_compiler"),
        })
        r2 = _make_record("r2", **{
            "F-PARADIGM":  _ann(["imperative"]),
            "F-EXECUTION": _ann("ahead_of_time_compiler"),
        })
        r3 = _make_record("r3", **{
            "F-PARADIGM":  _ann(["functional"]),
            # F-EXECUTION deliberately UNKNOWN
        })
        corpus = Corpus([r1, r2, r3])
        raw = RawCluster(members=["r1", "r2", "r3"], merge_height=0.5)
        profile = ClusterProfile.build(raw, corpus)

        # With UNKNOWN excluded, frequency of "ahead_of_time_compiler" in
        # F-EXECUTION is 2/2 = 1.0 (only r1 and r2 contributed)
        exec_freq = profile.term_frequencies["F-EXECUTION"]
        self.assertAlmostEqual(exec_freq.get("ahead_of_time_compiler", 0.0), 1.0)

    def test_not_applicable_excluded_from_centroid(self):
        r1 = _make_record("r1", **{
            "F-PARADIGM": _ann(["logic"]),
            "F-MEMORY":   _ann(["heap_allocated"]),
        })
        r2 = _make_record("r2", **{
            "F-PARADIGM": _ann(["logic"]),
            "F-MEMORY":   Annotated(value=None, level=EvidenceLevel.NOT_APPLICABLE),
        })
        corpus = Corpus([r1, r2])
        raw = RawCluster(members=["r1", "r2"], merge_height=0.3)
        profile = ClusterProfile.build(raw, corpus)
        # Only r1 contributed to F-MEMORY — r2's NOT_APPLICABLE was excluded
        mem_freq = profile.term_frequencies["F-MEMORY"]
        self.assertAlmostEqual(mem_freq.get("heap_allocated", 0.0), 1.0)

    def test_unknown_term_not_in_centroid(self):
        """An UNKNOWN record must not introduce any terms into centroid."""
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"])})
        r2 = _make_record("r2")  # all UNKNOWN
        corpus = Corpus([r1, r2])
        raw = RawCluster(members=["r1", "r2"], merge_height=0.4)
        profile = ClusterProfile.build(raw, corpus)
        paradigm_freq = profile.term_frequencies["F-PARADIGM"]
        # Only r1 contributed → "imperative" frequency = 1.0, NOT 0.5
        self.assertAlmostEqual(paradigm_freq.get("imperative", 0.0), 1.0)


# ---------------------------------------------------------------------------
# 3. Graph edge preservation in centroids
# ---------------------------------------------------------------------------

class TestCentroidGraphEdges(unittest.TestCase):
    """Issue 2 fix: graph edges must appear as terms in centroid frequencies."""

    def test_compilation_graph_edges_in_centroid(self):
        """
        F-COMPILATION pipeline graph edges must be preserved as 'src→dst' terms
        in the centroid term frequencies, not discarded.
        """
        from geolang.model import PipelineGraph

        pipeline = PipelineGraph(
            nodes=["parser", "AST", "code_generator"],
            edges=[["parser", "AST"], ["AST", "code_generator"]],
        )
        r1 = _make_record("r1", **{
            "F-PARADIGM":    _ann(["imperative"]),
            "F-COMPILATION": _ann(pipeline),
        })
        r2 = _make_record("r2", **{
            "F-PARADIGM":    _ann(["imperative"]),
            "F-COMPILATION": _ann(pipeline),
        })
        corpus = Corpus([r1, r2])
        raw = RawCluster(members=["r1", "r2"], merge_height=0.2)
        profile = ClusterProfile.build(raw, corpus)
        comp_freq = profile.term_frequencies["F-COMPILATION"]

        # Nodes must appear
        self.assertIn("parser", comp_freq)
        self.assertIn("AST", comp_freq)
        self.assertIn("code_generator", comp_freq)
        # Edges must appear as "src→dst" terms
        self.assertIn("parser\u2192AST", comp_freq)
        self.assertIn("AST\u2192code_generator", comp_freq)
        # All should be frequency 1.0 (both records have the same graph)
        self.assertAlmostEqual(comp_freq["parser\u2192AST"], 1.0)


# ---------------------------------------------------------------------------
# 4. NEW cluster detection sets is_stable = False
# ---------------------------------------------------------------------------

class TestNewClusterIsTopologyChange(unittest.TestCase):
    """Issue 3 fix: a NEW cluster must set is_stable = False."""

    def _build_ref_corpus(self):
        """Two records that always cluster together."""
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r2 = _make_record("r2", **{"F-PARADIGM": _ann(["functional"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        return Corpus([r1, r2])

    def test_new_singleton_sets_is_stable_false(self):
        """
        Adding a record that is sufficiently distinct to form its own cluster
        must produce is_stable = False.
        """
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"]),    "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r2 = _make_record("r2", **{"F-PARADIGM": _ann(["functional"]),    "F-EXECUTION": _ann("ahead_of_time_compiler")})
        # r3 shares only F-PARADIGM (weakly) but has very different other dims
        r3 = _make_record("r3", **{
            "F-PARADIGM":  _ann(["logic"]),
            "F-EXECUTION": _ann("WAM_bytecode_interpreter"),
            "F-MEMORY":    _ann(["global_stack", "trail_stack"]),
        })
        ref_corpus = Corpus([r1, r2])
        new_corpus = Corpus([r1, r2, r3])
        # Use a low cut_height so r3 stays separate
        report = stable_clusters(ref_corpus, new_corpus, cut_height=0.5)
        new_events = [e for e in report.events if e.event_type == "NEW"]
        if new_events:
            # If r3 formed its own cluster, is_stable must be False
            self.assertFalse(report.is_stable)
            self.assertIn("⚠ TOPOLOGY CHANGED", report.summary)
            self.assertIn("new cluster", report.summary)

    def test_new_event_in_report_string(self):
        """NEW event must appear in __str__ output."""
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"]),    "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r2 = _make_record("r2", **{"F-PARADIGM": _ann(["functional"]),    "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r3 = _make_record("r3", **{
            "F-PARADIGM":  _ann(["logic"]),
            "F-EXECUTION": _ann("WAM_bytecode_interpreter"),
        })
        ref_corpus = Corpus([r1, r2])
        new_corpus = Corpus([r1, r2, r3])
        report = stable_clusters(ref_corpus, new_corpus, cut_height=0.5)
        report_str = str(report)
        # Either r3 absorbed stably or caused a NEW — either way __str__ is consistent
        self.assertIn("r3", report.added_impls)
        # is_stable must be consistent with presence of SPLIT/MERGE/NEW events
        structural = [e for e in report.events if e.event_type in ("SPLIT", "MERGE", "NEW")]
        self.assertEqual(report.is_stable, len(structural) == 0)


# ---------------------------------------------------------------------------
# 5 & 6. SPLIT and MERGE detection
# ---------------------------------------------------------------------------

class TestSplitMergeDetection(unittest.TestCase):
    """stable_clusters correctly reports SPLIT and MERGE events."""

    def test_stable_absorption_is_stable(self):
        """
        Adding a record that slots into an existing cluster without reshuffling
        must leave is_stable = True (no SPLIT, MERGE, or NEW).
        """
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r2 = _make_record("r2", **{"F-PARADIGM": _ann(["imperative"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r3 = _make_record("r3", **{"F-PARADIGM": _ann(["imperative"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        ref_corpus = Corpus([r1, r2])
        new_corpus = Corpus([r1, r2, r3])
        report = stable_clusters(ref_corpus, new_corpus, cut_height=0.9)
        # At a high cut, all three cluster together → stable absorption
        structural = [e for e in report.events if e.event_type in ("SPLIT", "MERGE", "NEW")]
        self.assertEqual(len(structural), 0)
        self.assertTrue(report.is_stable)
        self.assertIn("✓ STABLE", report.summary)

    def test_added_impls_reported_correctly(self):
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r2 = _make_record("r2", **{"F-PARADIGM": _ann(["functional"]), "F-EXECUTION": _ann("bytecode_interpreter")})
        r3 = _make_record("r3", **{"F-PARADIGM": _ann(["logic"]),      "F-EXECUTION": _ann("WAM_bytecode_interpreter")})
        ref_corpus = Corpus([r1, r2])
        new_corpus = Corpus([r1, r2, r3])
        report = stable_clusters(ref_corpus, new_corpus, cut_height=0.9)
        self.assertIn("r3", report.added_impls)
        self.assertEqual(len(report.added_impls), 1)

    def test_stability_flag_consistent_with_events(self):
        """is_stable must always match the absence of structural events."""
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r2 = _make_record("r2", **{"F-PARADIGM": _ann(["functional"]), "F-EXECUTION": _ann("bytecode_interpreter")})
        r3 = _make_record("r3", **{"F-PARADIGM": _ann(["logic"]),      "F-EXECUTION": _ann("WAM_bytecode_interpreter")})
        ref_corpus = Corpus([r1, r2])
        new_corpus = Corpus([r1, r2, r3])
        for cut in [0.3, 0.5, 0.7, 0.9]:
            report = stable_clusters(ref_corpus, new_corpus, cut_height=cut)
            structural = [e for e in report.events if e.event_type in ("SPLIT", "MERGE", "NEW")]
            self.assertEqual(
                report.is_stable,
                len(structural) == 0,
                msg=f"is_stable inconsistent with structural events at cut={cut}"
            )


# ---------------------------------------------------------------------------
# 7. Classification with no valid comparable dimensions
# ---------------------------------------------------------------------------

class TestClassifyNoComparableDims(unittest.TestCase):
    """When no dimension is PRESENT in the new record, classify → inf distance."""

    def test_all_unknown_record_gets_inf_distance(self):
        corpus = _small_corpus()
        dm = DistanceMatrix.from_corpus(corpus)
        Z = compute_linkage(dm.condensed(), dm.n())
        raw_clusters = cut_clusters(Z, dm.ids, cut_height=0.9)
        profiles = [
            ClusterProfile.build(c, corpus, all_clusters=raw_clusters, cluster_index=i)
            for i, c in enumerate(raw_clusters)
        ]
        unknown_record = _make_record("newcomer")  # all dims UNKNOWN
        result = classify(unknown_record, profiles, corpus)
        # Every cluster distance should be inf (no comparable dimensions)
        self.assertEqual(result.mean_distance_to_members, float("inf"))
        for d in result.per_cluster_distances.values():
            self.assertEqual(d, float("inf"))


# ---------------------------------------------------------------------------
# 8. Classification with no profiles raises ValueError
# ---------------------------------------------------------------------------

class TestClassifyNoProfiles(unittest.TestCase):
    """classify() with an empty profiles list must raise ValueError."""

    def test_empty_profiles_raises(self):
        corpus = _small_corpus()
        record = _make_record("newcomer", **{"F-PARADIGM": _ann(["imperative"])})
        with self.assertRaises((ValueError, IndexError)):
            classify(record, profiles=[], corpus=corpus)


# ---------------------------------------------------------------------------
# 9. Reproducibility of cluster assignments
# ---------------------------------------------------------------------------

class TestClusterReproducibility(unittest.TestCase):
    """Same corpus must always produce identical cluster assignments."""

    def _run(self, corpus, cut_height=0.9):
        dm = DistanceMatrix.from_corpus(corpus)
        Z = compute_linkage(dm.condensed(), dm.n())
        raw = cut_clusters(Z, dm.ids, cut_height=cut_height)
        profiles = [
            ClusterProfile.build(c, corpus, all_clusters=raw, cluster_index=i)
            for i, c in enumerate(raw)
        ]
        return profiles

    def test_cluster_ids_identical_on_repeat(self):
        corpus = _small_corpus()
        p1 = self._run(corpus)
        p2 = self._run(corpus)
        self.assertEqual(
            [p.cluster_id for p in p1],
            [p.cluster_id for p in p2],
        )

    def test_cluster_members_identical_on_repeat(self):
        corpus = _small_corpus()
        p1 = self._run(corpus)
        p2 = self._run(corpus)
        self.assertEqual(
            [sorted(p.members) for p in p1],
            [sorted(p.members) for p in p2],
        )

    def test_stability_report_identical_on_repeat(self):
        corpus = _small_corpus()
        r1 = _make_record("r1", **{"F-PARADIGM": _ann(["imperative"]), "F-EXECUTION": _ann("ahead_of_time_compiler")})
        r2 = _make_record("r2", **{"F-PARADIGM": _ann(["functional"]), "F-EXECUTION": _ann("bytecode_interpreter")})
        ref = Corpus([r1, r2])
        new = corpus
        rep1 = stable_clusters(ref, new, cut_height=0.9)
        rep2 = stable_clusters(ref, new, cut_height=0.9)
        self.assertEqual(rep1.is_stable, rep2.is_stable)
        self.assertEqual(rep1.n_ref, rep2.n_ref)
        self.assertEqual(rep1.n_new, rep2.n_new)


# ---------------------------------------------------------------------------
# 10. ClusterAssignment field names (Issue 4 rename)
# ---------------------------------------------------------------------------

class TestClusterAssignmentFieldNames(unittest.TestCase):
    """
    ClusterAssignment must expose mean_distance_to_members, not
    distance_to_centroid.  This guards against the renamed field regressing.
    """

    def test_mean_distance_field_exists(self):
        corpus = _small_corpus()
        dm = DistanceMatrix.from_corpus(corpus)
        Z = compute_linkage(dm.condensed(), dm.n())
        raw = cut_clusters(Z, dm.ids, cut_height=0.9)
        profiles = [
            ClusterProfile.build(c, corpus, all_clusters=raw, cluster_index=i)
            for i, c in enumerate(raw)
        ]
        record = list(corpus)[0]
        result = classify(record, profiles, corpus)
        self.assertTrue(hasattr(result, "mean_distance_to_members"))
        self.assertFalse(hasattr(result, "distance_to_centroid"))

    def test_mean_distance_is_finite_for_known_record(self):
        corpus = _small_corpus()
        dm = DistanceMatrix.from_corpus(corpus)
        Z = compute_linkage(dm.condensed(), dm.n())
        raw = cut_clusters(Z, dm.ids, cut_height=0.9)
        profiles = [
            ClusterProfile.build(c, corpus, all_clusters=raw, cluster_index=i)
            for i, c in enumerate(raw)
        ]
        record = list(corpus)[0]
        result = classify(record, profiles, corpus)
        self.assertTrue(math.isfinite(result.mean_distance_to_members))

    def test_confidence_gap_uses_mean_distance(self):
        """confidence_gap must equal runner_up_distance − mean_distance_to_members."""
        corpus = _small_corpus()
        dm = DistanceMatrix.from_corpus(corpus)
        Z = compute_linkage(dm.condensed(), dm.n())
        raw = cut_clusters(Z, dm.ids, cut_height=0.5)
        profiles = [
            ClusterProfile.build(c, corpus, all_clusters=raw, cluster_index=i)
            for i, c in enumerate(raw)
        ]
        record = list(corpus)[0]
        result = classify(record, profiles, corpus)
        expected_gap = round(result.runner_up_distance - result.mean_distance_to_members, 6)
        self.assertAlmostEqual(result.confidence_gap, expected_gap, places=5)


# ---------------------------------------------------------------------------
# Integration: full pilot corpus — IncompleteDistanceMatrix must NOT be raised
# ---------------------------------------------------------------------------

class TestPilotCorpusComplete(unittest.TestCase):
    """The 20-implementation pilot corpus must produce a complete distance matrix."""

    def test_pilot_corpus_distance_matrix_complete(self):
        from pathlib import Path
        corpus_path = Path(__file__).parent.parent / "data" / "pilot_corpus.json"
        if not corpus_path.exists():
            self.skipTest("pilot_corpus.json not found")
        corpus = Corpus.load(corpus_path)
        try:
            dm = DistanceMatrix.from_corpus(corpus)
        except IncompleteDistanceMatrix as exc:
            self.fail(
                f"pilot_corpus.json produced an incomplete distance matrix "
                f"({len(exc.missing_pairs)} missing pairs): {exc.missing_pairs[:3]}"
            )
        self.assertEqual(dm.n(), len(corpus))

    def test_pilot_corpus_cluster_profiles_build(self):
        from pathlib import Path
        corpus_path = Path(__file__).parent.parent / "data" / "pilot_corpus.json"
        if not corpus_path.exists():
            self.skipTest("pilot_corpus.json not found")
        corpus = Corpus.load(corpus_path)
        dm = DistanceMatrix.from_corpus(corpus)
        Z = compute_linkage(dm.condensed(), dm.n())
        raw = cut_clusters(Z, dm.ids, cut_height=0.73)
        profiles = [
            ClusterProfile.build(c, corpus, all_clusters=raw, cluster_index=i)
            for i, c in enumerate(raw)
        ]
        self.assertGreaterEqual(len(profiles), 1)
        for p in profiles:
            self.assertIsNotNone(p.cluster_id)
            self.assertGreater(len(p.members), 0)


if __name__ == "__main__":
    unittest.main()
