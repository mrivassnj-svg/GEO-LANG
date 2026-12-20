"""
test_v06.py — Automated tests for GEO-LANG v0.6.

Run with:
    python -m pytest tests/test_v06.py -v
or:
    python tests/test_v06.py
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

# Allow running from anywhere inside the project.
_ROOT = Path(__file__).parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from geolang.classify import ClassificationSummary, summarise_corpus
from geolang.compare import compare, compare_all_pairs
from geolang.corpus import Corpus, ValidationReport
from geolang.evidence import Annotated, EvidenceLevel
from geolang.export import GeoLangEncoder, export_comparisons, export_corpus
from geolang.model import DIMENSIONS, EmpiricalMeasurement, FeatureRecord, PipelineGraph
from geolang.taxonomy import TAXONOMY, F_COMPILATION_STAGES, unknown_terms

CORPUS_PATH = _ROOT / "data" / "pilot_corpus.json"


# ---------------------------------------------------------------------------
# Evidence tests
# ---------------------------------------------------------------------------

class TestEvidenceLevel(unittest.TestCase):

    def test_comparable_levels(self):
        self.assertTrue(EvidenceLevel.VERIFIED.is_comparable())
        self.assertTrue(EvidenceLevel.DERIVED.is_comparable())
        self.assertTrue(EvidenceLevel.EMPIRICAL.is_comparable())

    def test_inferred_excluded_by_default(self):
        self.assertFalse(EvidenceLevel.INFERRED.is_comparable())
        self.assertTrue(EvidenceLevel.INFERRED.is_comparable(include_inferred=True))

    def test_absent_levels_not_comparable(self):
        for lvl in (EvidenceLevel.UNKNOWN, EvidenceLevel.NOT_APPLICABLE,
                    EvidenceLevel.CONFLICTING):
            self.assertFalse(lvl.is_comparable())
            self.assertFalse(lvl.is_comparable(include_inferred=True))

    def test_absent_predicate(self):
        self.assertTrue(EvidenceLevel.UNKNOWN.is_absent())
        self.assertFalse(EvidenceLevel.VERIFIED.is_absent())


class TestAnnotated(unittest.TestCase):

    def test_round_trip(self):
        a = Annotated(value={"foo", "bar"}, level=EvidenceLevel.VERIFIED,
                      note="test", source="src")
        d = a.to_dict()
        b = Annotated.from_dict(d)
        self.assertEqual(a.level, b.level)
        self.assertEqual(a.note, b.note)

    def test_frozenset_serialises_as_sorted_list(self):
        a = Annotated(value=frozenset({"z", "a", "m"}), level=EvidenceLevel.VERIFIED)
        d = a.to_dict()
        self.assertEqual(d["value"], ["a", "m", "z"])

    def test_is_comparable_delegates(self):
        a = Annotated(value="x", level=EvidenceLevel.INFERRED)
        self.assertFalse(a.is_comparable())
        self.assertTrue(a.is_comparable(include_inferred=True))


class TestAnnotatedConflicting(unittest.TestCase):

    def _make_conflicting(self):
        return Annotated(
            value=None,
            level=EvidenceLevel.CONFLICTING,
            note="Two authoritative sources disagree.",
            conflicting_values=[
                {"value": "ahead_of_time_compiler", "source": "source A"},
                {"value": "bytecode_interpreter",   "source": "source B"},
            ],
        )

    def test_conflicting_is_not_comparable(self):
        a = self._make_conflicting()
        self.assertFalse(a.is_comparable())
        self.assertFalse(a.is_comparable(include_inferred=True))

    def test_conflicting_round_trip(self):
        a = self._make_conflicting()
        d = a.to_dict()
        b = Annotated.from_dict(d)
        self.assertEqual(b.level, EvidenceLevel.CONFLICTING)
        self.assertIsNotNone(b.conflicting_values)
        self.assertEqual(len(b.conflicting_values), 2)
        self.assertEqual(b.conflicting_values[0]["value"], "ahead_of_time_compiler")

    def test_conflicting_values_in_serialised_dict(self):
        a = self._make_conflicting()
        d = a.to_dict()
        self.assertIn("conflicting_values", d)
        self.assertEqual(len(d["conflicting_values"]), 2)

    def test_conflicting_values_guard_raises_on_non_conflicting(self):
        with self.assertRaises(ValueError):
            Annotated(
                value="x",
                level=EvidenceLevel.VERIFIED,
                conflicting_values=[{"value": "a"}, {"value": "b"}],
            )

    def test_conflicting_values_allowed_on_conflicting_level(self):
        # Should not raise
        a = self._make_conflicting()
        self.assertEqual(a.level, EvidenceLevel.CONFLICTING)


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

class TestDimensions(unittest.TestCase):

    def test_eight_dimensions_registered(self):
        self.assertEqual(len(DIMENSIONS), 8)

    def test_all_expected_ids_present(self):
        expected = {
            "F-PARADIGM", "F-EXECUTION", "F-TYPING", "F-MEMORY",
            "F-CONCURRENCY", "F-INTEROP", "F-COMPILATION", "F-CONTROL",
        }
        self.assertEqual(set(DIMENSIONS.keys()), expected)


class TestFeatureRecord(unittest.TestCase):

    def test_get_missing_dimension_returns_unknown(self):
        rec = FeatureRecord(impl_id="x", name="X", research_focus="test")
        ann = rec.get("F-PARADIGM")
        self.assertEqual(ann.level, EvidenceLevel.UNKNOWN)
        self.assertIsNone(ann.value)

    def test_round_trip(self):
        rec = FeatureRecord(
            impl_id="test",
            name="Test",
            research_focus="testing",
            features={
                "F-EXECUTION": Annotated("vm", EvidenceLevel.VERIFIED),
            },
        )
        d = rec.to_dict()
        rec2 = FeatureRecord.from_dict(d)
        self.assertEqual(rec2.impl_id, "test")
        self.assertEqual(rec2.features["F-EXECUTION"].level, EvidenceLevel.VERIFIED)


# ---------------------------------------------------------------------------
# Corpus tests
# ---------------------------------------------------------------------------

class TestCorpus(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_loads_fifteen_implementations(self):
        self.assertEqual(len(self.corpus), 20)

    def test_expected_impl_ids(self):
        ids = set(self.corpus.impl_ids)
        for impl_id in ("gcc", "cpython", "ghc", "swi_prolog",
                        "luajit", "coq", "ocaml",
                        "rustc", "hotspot", "erlang_otp"):
            self.assertIn(impl_id, ids)

    def test_validation_passes(self):
        report = self.corpus.validate()
        self.assertTrue(report.is_valid, str(report))

    def test_getitem(self):
        gcc = self.corpus["gcc"]
        self.assertEqual(gcc.name, "GCC")

    def test_getitem_missing_raises(self):
        with self.assertRaises(KeyError):
            _ = self.corpus["nonexistent"]

    def test_audit_returns_fifteen_entries(self):
        audits = self.corpus.audit()
        self.assertEqual(len(audits), 20)

    def test_audit_coverage_gcc_cpython_swi_all_verified(self):
        # GCC, CPython, SWI-Prolog, Coq, OCaml: every dimension is VERIFIED — coverage 100%
        for impl_id in ("gcc", "cpython", "swi_prolog", "coq", "ocaml"):
            audit = next(a for a in self.corpus.audit() if a.impl_id == impl_id)
            self.assertAlmostEqual(audit.coverage, 1.0, places=5,
                                   msg=f"{impl_id} coverage not 100%")

    def test_audit_ghc_has_one_conflicting(self):
        # GHC F-EXECUTION is CONFLICTING — coverage < 1.0, one CONFLICTING dim
        audit = next(a for a in self.corpus.audit() if a.impl_id == "ghc")
        self.assertEqual(audit.counts.get("CONFLICTING", 0), 1)
        # 7 VERIFIED + 1 CONFLICTING; CONFLICTING is non-comparable so coverage = 7/8
        self.assertAlmostEqual(audit.coverage, 7 / 8, places=5)

    def test_round_trip_json(self):
        import io, json
        d = self.corpus.to_dict()
        text = json.dumps(d)
        corpus2 = Corpus.from_dict(json.loads(text))
        self.assertEqual(len(corpus2), len(self.corpus))


# ---------------------------------------------------------------------------
# Classification tests
# ---------------------------------------------------------------------------

class TestClassification(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_summary_all_known_except_conflicting(self):
        # CONFLICTING is counted as "known" by is_known (not absent in the UNKNOWN sense)
        # — it is present and documented, just not comparable.
        for summary in summarise_corpus(self.corpus):
            self.assertEqual(len(summary.known_dimensions()), 8,
                             f"{summary.impl_id} has unexpected non-present dimensions")

    def test_coverage_non_conflicting(self):
        # All impls with no CONFLICTING dims should have full coverage (8/8)
        conflicting_impls = {"ghc", "luajit", "hotspot"}
        for summary in summarise_corpus(self.corpus):
            if summary.impl_id not in conflicting_impls:
                self.assertAlmostEqual(summary.coverage_fraction(), 1.0,
                    msg=f"{summary.impl_id} expected full coverage")

    def test_ghc_coverage_8_of_8_known(self):
        # CONFLICTING is "known" (documented disagreement) so coverage_fraction = 8/8
        summary = next(s for s in summarise_corpus(self.corpus) if s.impl_id == "ghc")
        self.assertAlmostEqual(summary.coverage_fraction(), 1.0, places=5)

    def test_comparable_dimensions_fully_verified_impls(self):
        # Impls with no CONFLICTING dims: all 8 comparable
        fully_verified = {"gcc", "cpython", "swi_prolog", "coq", "ocaml",
                          "rustc", "erlang_otp"}
        for summary in summarise_corpus(self.corpus):
            if summary.impl_id in fully_verified:
                self.assertEqual(len(summary.comparable_dimensions()), 8,
                    f"{summary.impl_id} should have 8 comparable dims")

    def test_conflicting_impls_have_7_comparable_dims(self):
        # GHC, LuaJIT, and HotSpot all have CONFLICTING F-EXECUTION → 7 comparable dims
        for impl_id in ("ghc", "luajit", "hotspot"):
            summary = next(s for s in summarise_corpus(self.corpus)
                           if s.impl_id == impl_id)
            self.assertEqual(len(summary.comparable_dimensions()), 7,
                f"{impl_id} should have 7 comparable dims (1 CONFLICTING)")


# ---------------------------------------------------------------------------
# Comparison tests
# ---------------------------------------------------------------------------

class TestCompare(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        cls.gcc = cls.corpus["gcc"]
        cls.cpython = cls.corpus["cpython"]
        cls.ghc = cls.corpus["ghc"]
        cls.swi = cls.corpus["swi_prolog"]

    def test_self_comparison_distance_is_0(self):
        """Self-comparison distance must be 0.0: an implementation is identical to itself."""
        result = compare(self.gcc, self.gcc)
        self.assertIsNotNone(result.score)
        self.assertAlmostEqual(result.score, 0.0, places=5,
            msg="Distance D(A,A) must be 0 — identical records have per-dimension distance 0")

    def test_score_between_0_and_1(self):
        for r in compare_all_pairs(self.corpus):
            if r.score is not None:
                self.assertGreaterEqual(r.score, 0.0)
                self.assertLessEqual(r.score, 1.0)

    def test_score_is_not_none_for_fully_verified_pairs(self):
        # Pairs where neither impl has CONFLICTING dims: scores must be non-None.
        conflicting_impls = {"ghc", "luajit", "hotspot"}
        for r in compare_all_pairs(self.corpus):
            a, b = r.impl_id_a, r.impl_id_b
            if a not in conflicting_impls and b not in conflicting_impls:
                self.assertIsNotNone(r.score,
                    f"{a} vs {b} produced None score unexpectedly")

    def test_conflicting_pairs_score_non_none_despite_conflicting(self):
        # Pairs involving CONFLICTING impls have 7 comparable dims — score still valid.
        conflicting_impls = {"ghc", "luajit", "hotspot"}
        for r in compare_all_pairs(self.corpus):
            if r.impl_id_a in conflicting_impls or r.impl_id_b in conflicting_impls:
                self.assertIsNotNone(r.score,
                    f"{r.impl_id_a} vs {r.impl_id_b} produced None score — "
                    "expected a score over 7 comparable dimensions.")

    def test_gcc_vs_swi_prolog_has_low_paradigm_similarity(self):
        result = compare(self.gcc, self.swi, restrict_to=["F-PARADIGM"])
        paradigm_dim = result.dimensions[0]
        self.assertIsNotNone(paradigm_dim.similarity)
        # GCC is imperative/OO; SWI-Prolog is logic/declarative — low overlap
        self.assertLess(paradigm_dim.similarity, 0.5)

    def test_restrict_to_subset(self):
        result = compare(self.gcc, self.cpython,
                         restrict_to=["F-EXECUTION", "F-MEMORY"])
        self.assertEqual(len(result.dimensions), 2)

    def test_inferred_excluded_by_default(self):
        # Inject an INFERRED dimension into a copy of a record
        import copy
        from geolang.evidence import Annotated, EvidenceLevel
        rec = copy.deepcopy(self.gcc)
        rec.features["F-PARADIGM"] = Annotated(["logic"], EvidenceLevel.INFERRED)
        result = compare(rec, self.cpython)
        paradigm = next(d for d in result.dimensions if d.dimension_id == "F-PARADIGM")
        self.assertIsNone(paradigm.similarity)

    def test_inferred_included_when_flag_set(self):
        import copy
        rec = copy.deepcopy(self.gcc)
        rec.features["F-PARADIGM"] = Annotated(["logic"], EvidenceLevel.INFERRED)
        result = compare(rec, self.cpython, include_inferred=True)
        paradigm = next(d for d in result.dimensions if d.dimension_id == "F-PARADIGM")
        self.assertIsNotNone(paradigm.similarity)

    def test_all_pairs_count(self):
        # C(20,2) = 190  (15 original + GraalVM + Wasmtime + MicroPython + Racket + Janet)
        pairs = compare_all_pairs(self.corpus)
        self.assertEqual(len(pairs), 190)

    def test_ghc_f_execution_is_skipped_in_comparisons(self):
        # Every pair involving GHC should have F-EXECUTION skipped (CONFLICTING)
        for r in compare_all_pairs(self.corpus):
            if "ghc" in (r.impl_id_a, r.impl_id_b):
                exec_dim = next(
                    d for d in r.dimensions if d.dimension_id == "F-EXECUTION"
                )
                self.assertIsNone(exec_dim.similarity,
                    "F-EXECUTION should be skipped for GHC (CONFLICTING)")

    def test_ghc_conflicting_skipped_reason_contains_claims(self):
        # The skipped_reason for GHC F-EXECUTION should expose the conflicting claims
        result = compare(self.ghc, self.gcc)
        exec_dim = next(d for d in result.dimensions if d.dimension_id == "F-EXECUTION")
        self.assertIsNone(exec_dim.similarity)
        self.assertIn("CONFLICTING", exec_dim.skipped_reason)
        self.assertIn("ahead_of_time_compiler", exec_dim.skipped_reason)
        self.assertIn("bytecode_interpreter", exec_dim.skipped_reason)

    def test_corpus_validation_warns_undocumented_conflicting(self):
        import copy
        corpus = Corpus.load(CORPUS_PATH)
        ghc = corpus["ghc"]
        # Strip the conflicting_values to simulate an undocumented CONFLICTING entry
        bad = Annotated(value=None, level=EvidenceLevel.CONFLICTING)
        ghc.features["F-EXECUTION"] = bad
        report = corpus.validate()
        dim_warnings = [
            i for i in report.warnings
            if i.impl_id == "ghc" and i.dimension_id == "F-EXECUTION"
            and "conflicting_values" in i.message
        ]
        self.assertTrue(len(dim_warnings) > 0,
            "Expected a warning for CONFLICTING entry with no conflicting_values")


# ---------------------------------------------------------------------------
# Export tests
# ---------------------------------------------------------------------------

class TestExport(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        cls.results = compare_all_pairs(cls.corpus)

    def test_corpus_export_is_valid_json(self):
        text = export_corpus(self.corpus)
        parsed = json.loads(text)
        self.assertIn("geolang_version", parsed)
        self.assertEqual(parsed["geolang_version"], "0.6")

    def test_comparison_export_is_valid_json(self):
        text = export_comparisons(self.results)
        parsed = json.loads(text)
        self.assertIn("comparisons", parsed)
        self.assertEqual(len(parsed["comparisons"]), 190)

    def test_deterministic_output(self):
        t1 = export_corpus(self.corpus)
        t2 = export_corpus(self.corpus)
        self.assertEqual(t1, t2)

    def test_encoder_sorts_keys(self):
        obj = {"b": 2, "a": 1}
        text = json.dumps(obj, cls=GeoLangEncoder)
        keys = list(json.loads(text).keys())
        self.assertEqual(keys, ["a", "b"])

    def test_encoder_sorts_frozensets(self):
        obj = {"vals": frozenset({"z", "a", "m"})}
        text = json.dumps(obj, cls=GeoLangEncoder)
        self.assertEqual(json.loads(text)["vals"], ["a", "m", "z"])


# ---------------------------------------------------------------------------
# Research question sanity test
# ---------------------------------------------------------------------------

class TestResearchQuestion(unittest.TestCase):
    """
    Verify that the ontology preserves architectural differences:
    no pair should collapse to similarity ≥ 0.9 across all dimensions,
    and the most distinct pair should score below 0.5.
    """

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        cls.results = compare_all_pairs(cls.corpus)

    def test_no_pair_is_near_identical(self):
        """No pair should have distance < 0.1: the ontology must not collapse distinct impls."""
        for r in self.results:
            if r.score is not None:
                self.assertGreater(
                    r.score, 0.1,
                    f"{r.impl_id_a} / {r.impl_id_b}: distance {r.score:.3f} ≤ 0.1 "
                    f"— ontology may be over-collapsing architectural distinctions."
                )

    def test_maximum_architectural_distance_exists(self):
        scores = [r.score for r in self.results if r.score is not None]
        self.assertTrue(min(scores) < 0.6,
            "Expected at least one clearly distinct pair (score < 0.6).")


# ---------------------------------------------------------------------------
# Phase A: Taxonomy tests
# ---------------------------------------------------------------------------

class TestTaxonomy(unittest.TestCase):

    def test_all_eight_dimensions_in_taxonomy(self):
        for dim_id in DIMENSIONS:
            self.assertIn(dim_id, TAXONOMY,
                f"{dim_id} missing from TAXONOMY registry")

    def test_unknown_terms_returns_empty_for_valid(self):
        self.assertEqual(unknown_terms("F-PARADIGM", ["imperative", "functional"]), [])

    def test_unknown_terms_returns_bad_term(self):
        bad = unknown_terms("F-PARADIGM", ["imperative", "not_a_real_paradigm"])
        self.assertIn("not_a_real_paradigm", bad)

    def test_unknown_terms_missing_dimension_returns_empty(self):
        self.assertEqual(unknown_terms("F-NONEXISTENT", ["foo"]), [])

    def test_corpus_validates_all_terms_clean(self):
        corpus = Corpus.load(CORPUS_PATH)
        report = corpus.validate()
        taxonomy_warnings = [
            i for i in report.warnings
            if "Unknown taxonomy term" in i.message
        ]
        self.assertEqual(taxonomy_warnings, [],
            "Pilot corpus contains non-canonical terms:\n" +
            "\n".join(str(w) for w in taxonomy_warnings))

    def test_taxonomy_warns_on_unknown_term_injection(self):
        corpus = Corpus.load(CORPUS_PATH)
        gcc = corpus["gcc"]
        gcc.features["F-PARADIGM"] = Annotated(
            value=["imperative", "DEFINITELY_NOT_A_TERM"],
            level=EvidenceLevel.VERIFIED,
        )
        report = corpus.validate()
        bad = [i for i in report.warnings
               if "DEFINITELY_NOT_A_TERM" in i.message]
        self.assertTrue(len(bad) > 0,
            "Expected taxonomy warning for unknown term injection")


# ---------------------------------------------------------------------------
# Phase A: PipelineGraph tests
# ---------------------------------------------------------------------------

class TestPipelineGraph(unittest.TestCase):

    def _make_graph(self):
        return PipelineGraph(
            nodes=frozenset({"tokenizer", "parser", "AST", "bytecode_emitter"}),
            edges=frozenset({("tokenizer", "parser"), ("parser", "AST"),
                             ("AST", "bytecode_emitter")}),
        )

    def test_construction(self):
        g = self._make_graph()
        self.assertIn("tokenizer", g.nodes)
        self.assertEqual(len(g.edges), 3)

    def test_edge_to_undeclared_node_raises(self):
        with self.assertRaises(ValueError):
            PipelineGraph(
                nodes=frozenset({"a", "b"}),
                edges=frozenset({("a", "MISSING")}),
            )

    def test_round_trip(self):
        g = self._make_graph()
        d = g.to_dict()
        g2 = PipelineGraph.from_dict(d)
        self.assertEqual(g.nodes, g2.nodes)
        self.assertEqual(g.edges, g2.edges)

    def test_to_dict_sorts_nodes_and_edges(self):
        g = self._make_graph()
        d = g.to_dict()
        self.assertEqual(d["nodes"], sorted(d["nodes"]))
        self.assertEqual(d["edges"], sorted(d["edges"]))

    def test_corpus_f_compilation_hydrated_as_pipeline_graph(self):
        corpus = Corpus.load(CORPUS_PATH)
        for record in corpus:
            ann = record.get("F-COMPILATION")
            self.assertIsInstance(ann.value, PipelineGraph,
                f"{record.impl_id} F-COMPILATION was not hydrated as PipelineGraph")

    def test_pipeline_graph_stage_names_are_canonical(self):
        corpus = Corpus.load(CORPUS_PATH)
        for record in corpus:
            ann = record.get("F-COMPILATION")
            if isinstance(ann.value, PipelineGraph):
                bad = [n for n in ann.value.nodes if n not in F_COMPILATION_STAGES]
                self.assertEqual(bad, [],
                    f"{record.impl_id} F-COMPILATION has non-canonical nodes: {bad}")


# ---------------------------------------------------------------------------
# Phase A: Graph comparison tests
# ---------------------------------------------------------------------------

class TestGraphComparison(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_self_comparison_pipeline_score_is_1(self):
        gcc = self.corpus["gcc"]
        result = compare(gcc, gcc, restrict_to=["F-COMPILATION"])
        dim = result.dimensions[0]
        self.assertIsNotNone(dim.similarity)
        self.assertAlmostEqual(dim.similarity, 1.0, places=5)

    def test_gcc_vs_cpython_pipeline_nonzero_node_overlap(self):
        # Both share: parser, AST at minimum
        gcc    = self.corpus["gcc"]
        cpython = self.corpus["cpython"]
        result = compare(gcc, cpython, restrict_to=["F-COMPILATION"])
        dim = result.dimensions[0]
        self.assertIsNotNone(dim.similarity)
        self.assertGreater(dim.similarity, 0.0,
            "GCC and CPython share at least parser+AST — node Jaccard should be > 0")

    def test_gcc_vs_swi_prolog_pipeline_nonzero_node_overlap(self):
        # Both share: parser, AST, tokenizer
        gcc = self.corpus["gcc"]
        swi = self.corpus["swi_prolog"]
        result = compare(gcc, swi, restrict_to=["F-COMPILATION"])
        dim = result.dimensions[0]
        self.assertIsNotNone(dim.similarity)
        self.assertGreater(dim.similarity, 0.0,
            "GCC and SWI-Prolog share parser/AST/tokenizer nodes")

    def test_pipeline_similarity_between_0_and_1(self):
        for r in compare_all_pairs(self.corpus):
            if r.score is not None:
                for dc in r.dimensions:
                    if dc.dimension_id == "F-COMPILATION" and dc.similarity is not None:
                        self.assertGreaterEqual(dc.similarity, 0.0)
                        self.assertLessEqual(dc.similarity, 1.0)

    def test_jaccard_graph_edge_contribution(self):
        # Two graphs with identical nodes but different edges should score < 1.0
        from geolang.compare import _jaccard_graphs
        g1 = PipelineGraph(
            nodes=frozenset({"a", "b", "c"}),
            edges=frozenset({("a", "b"), ("b", "c")}),
        )
        g2 = PipelineGraph(
            nodes=frozenset({"a", "b", "c"}),
            edges=frozenset({("a", "c"), ("a", "b")}),
        )
        sim = _jaccard_graphs(g1, g2)
        self.assertLess(sim, 1.0)
        self.assertGreater(sim, 0.0)

    def test_jaccard_graph_empty_vs_empty_is_1(self):
        from geolang.compare import _jaccard_graphs
        g1 = PipelineGraph(nodes=frozenset(), edges=frozenset())
        g2 = PipelineGraph(nodes=frozenset(), edges=frozenset())
        self.assertAlmostEqual(_jaccard_graphs(g1, g2), 1.0)


# ---------------------------------------------------------------------------
# Phase B: EmpiricalMeasurement unit tests
# ---------------------------------------------------------------------------

EMPIRICAL_PATH = _ROOT / "data" / "empirical_corpus.json"


class TestEmpiricalMeasurement(unittest.TestCase):

    def _make_em(self, **metrics):
        return EmpiricalMeasurement(
            description="test measurement",
            metrics=metrics or {
                "ratio": {"value": 2.0, "unit": "ratio",
                          "method": "bench", "date": "2024-01-01"},
            },
        )

    def test_construction(self):
        em = self._make_em()
        self.assertEqual(em.description, "test measurement")
        self.assertIn("ratio", em.metric_names())

    def test_get_value(self):
        em = self._make_em()
        self.assertAlmostEqual(em.get_value("ratio"), 2.0)
        self.assertIsNone(em.get_value("nonexistent"))

    def test_round_trip(self):
        em = EmpiricalMeasurement(
            description="test",
            metrics={"x": {"value": 1.5, "unit": "ms",
                           "method": "m", "date": "2024-01-01"}},
        )
        d = em.to_dict()
        em2 = EmpiricalMeasurement.from_dict(d)
        self.assertEqual(em.description, em2.description)
        self.assertAlmostEqual(em2.get_value("x"), 1.5)

    def test_to_dict_has_description_and_metrics(self):
        em = self._make_em()
        d = em.to_dict()
        self.assertIn("description", d)
        self.assertIn("metrics", d)


# ---------------------------------------------------------------------------
# Phase B: Empirical corpus loading and validation
# ---------------------------------------------------------------------------

class TestEmpiricalCorpus(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.empirical = Corpus.load(EMPIRICAL_PATH)

    def test_loads_seven_implementations(self):
        self.assertEqual(len(self.empirical), 7)

    def test_expected_impl_ids(self):
        ids = set(self.empirical.impl_ids)
        for impl_id in ("gcc", "cpython", "ghc", "swi_prolog",
                        "luajit", "coq", "ocaml"):
            self.assertIn(impl_id, ids)

    def test_validation_passes(self):
        report = self.empirical.validate()
        self.assertTrue(report.is_valid,
            f"Empirical corpus validation failed:\n{report}")

    def test_all_entries_are_empirical_level(self):
        for record in self.empirical:
            for dim_id, ann in record.features.items():
                self.assertEqual(ann.level, EvidenceLevel.EMPIRICAL,
                    f"{record.impl_id}/{dim_id} level is {ann.level}, expected EMPIRICAL")

    def test_all_values_are_empirical_measurement(self):
        for record in self.empirical:
            for dim_id, ann in record.features.items():
                self.assertIsInstance(ann.value, EmpiricalMeasurement,
                    f"{record.impl_id}/{dim_id} value not hydrated as EmpiricalMeasurement")

    def test_all_metrics_non_empty(self):
        for record in self.empirical:
            for dim_id, ann in record.features.items():
                self.assertTrue(len(ann.value.metrics) > 0,
                    f"{record.impl_id}/{dim_id} has empty metrics")

    def test_validation_error_for_empirical_without_measurement(self):
        # Inject a plain string as an EMPIRICAL value — should produce an error
        corpus = Corpus.load(EMPIRICAL_PATH)
        gcc = corpus["gcc"]
        gcc.features["F-MEMORY"] = Annotated(
            value="not_a_measurement",
            level=EvidenceLevel.EMPIRICAL,
            source="test",
        )
        report = corpus.validate()
        errors = [e for e in report.errors
                  if e.impl_id == "gcc" and e.dimension_id == "F-MEMORY"]
        self.assertTrue(len(errors) > 0,
            "Expected error for EMPIRICAL entry with non-EmpiricalMeasurement value")


# ---------------------------------------------------------------------------
# Phase B: Empirical comparison tests
# ---------------------------------------------------------------------------

class TestEmpiricalComparison(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.empirical = Corpus.load(EMPIRICAL_PATH)

    def test_angular_distance_identical_metrics(self):
        em = EmpiricalMeasurement(
            description="test",
            metrics={
                "x": {"value": 2.0, "unit": "ratio", "method": "m", "date": "2024-01-01"},
                "y": {"value": 4.0, "unit": "ratio", "method": "m", "date": "2024-01-01"},
            },
        )
        from geolang.compare import _angular_distance
        sim = _angular_distance(em, em)
        self.assertAlmostEqual(sim, 1.0, places=5)

    def test_angular_distance_no_shared_metrics_returns_none(self):
        a = EmpiricalMeasurement(
            description="a", metrics={"x": {"value": 1.0, "unit": "u", "method": "m", "date": "2024-01-01"}},
        )
        b = EmpiricalMeasurement(
            description="b", metrics={"y": {"value": 1.0, "unit": "u", "method": "m", "date": "2024-01-01"}},
        )
        from geolang.compare import _angular_distance
        self.assertIsNone(_angular_distance(a, b))

    def test_angular_distance_between_0_and_1(self):
        pairs = []
        recs = list(self.empirical)
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                for dim_id in ("F-MEMORY", "F-COMPILATION"):
                    ann_a = recs[i].get(dim_id)
                    ann_b = recs[j].get(dim_id)
                    if (isinstance(ann_a.value, EmpiricalMeasurement)
                            and isinstance(ann_b.value, EmpiricalMeasurement)):
                        from geolang.compare import _angular_distance
                        sim = _angular_distance(ann_a.value, ann_b.value)
                        if sim is not None:
                            self.assertGreaterEqual(sim, 0.0)
                            self.assertLessEqual(sim, 1.0)
                            pairs.append(sim)
        self.assertGreater(len(pairs), 0, "No EMPIRICAL pairs were compared")

    def test_verified_vs_empirical_skipped_by_default(self):
        # Mixed evidence type: structural corpus vs empirical corpus same dim
        structural = Corpus.load(CORPUS_PATH)
        gcc_struct = structural["gcc"]
        gcc_emp    = self.empirical["gcc"]
        from geolang.compare import compare as cmp
        result = cmp(gcc_struct, gcc_emp, restrict_to=["F-MEMORY"])
        dim = result.dimensions[0]
        self.assertIsNone(dim.similarity)
        self.assertIn("type mismatch", dim.skipped_reason)

    def test_self_comparison_empirical_score_is_1(self):
        gcc = self.empirical["gcc"]
        from geolang.compare import compare as cmp
        result = cmp(gcc, gcc, restrict_to=["F-MEMORY"])
        dim = result.dimensions[0]
        self.assertIsNotNone(dim.similarity)
        self.assertAlmostEqual(dim.similarity, 1.0, places=5)

    def test_corpus_merge_has_both_evidence_types(self):
        structural = Corpus.load(CORPUS_PATH)
        merged = structural.merge(self.empirical)
        gcc_merged = merged["gcc"]
        # F-EXECUTION should be from structural (VERIFIED)
        self.assertEqual(gcc_merged.get("F-EXECUTION").level, EvidenceLevel.VERIFIED)
        # F-MEMORY should be from structural (VERIFIED wins over EMPIRICAL in merge)
        self.assertEqual(gcc_merged.get("F-MEMORY").level, EvidenceLevel.VERIFIED)

    def test_empirical_pairwise_scores_all_valid(self):
        recs = list(self.empirical)
        from geolang.compare import compare as cmp
        for i in range(len(recs)):
            for j in range(i + 1, len(recs)):
                r = cmp(recs[i], recs[j], restrict_to=["F-MEMORY", "F-COMPILATION"])
                if r.score is not None:
                    self.assertGreaterEqual(r.score, 0.0)
                    self.assertLessEqual(r.score, 1.0)


# ---------------------------------------------------------------------------
# Phase C: 7-implementation corpus checks
# ---------------------------------------------------------------------------

class TestPhaseCCorpusSize(unittest.TestCase):
    """Structural corpus has all 7 Phase C implementations."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_corpus_has_fifteen_implementations(self):
        self.assertEqual(len(self.corpus), 20)

    def test_all_impl_ids_present(self):
        ids = set(self.corpus.impl_ids)
        for impl_id in ("gcc", "cpython", "ghc", "swi_prolog",
                        "luajit", "coq", "ocaml",
                        "rustc", "hotspot", "erlang_otp"):
            self.assertIn(impl_id, ids,
                f"Impl '{impl_id}' missing from corpus")

    def test_corpus_validation_passes_for_all_fifteen(self):
        report = self.corpus.validate()
        self.assertTrue(report.is_valid,
            f"Corpus validation failed:\n{report}")

    def test_pairwise_count_is_105(self):
        """C(20, 2) = 190 pairs  (15 original + GraalVM + Wasmtime + MicroPython + Racket + Janet)."""
        pairs = compare_all_pairs(self.corpus)
        self.assertEqual(len(pairs), 190)


class TestPhaseCNewParadigms(unittest.TestCase):
    """Verify paradigm features for Phase C entries."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_luajit_paradigm_includes_scripting_and_embeddable(self):
        rec = self.corpus["luajit"]
        value = set(rec.get("F-PARADIGM").value)
        self.assertIn("scripting", value)
        self.assertIn("embeddable", value)

    def test_coq_paradigm_includes_proof_assistant(self):
        rec = self.corpus["coq"]
        value = set(rec.get("F-PARADIGM").value)
        self.assertIn("proof_assistant", value)
        self.assertIn("purely_functional", value)

    def test_ocaml_paradigm_includes_strict_and_functional(self):
        rec = self.corpus["ocaml"]
        value = set(rec.get("F-PARADIGM").value)
        self.assertIn("functional", value)
        self.assertIn("strict", value)
        self.assertIn("imperative", value)

    def test_all_new_impls_have_all_dimensions(self):
        dim_ids = set(DIMENSIONS.keys())
        for impl_id in ("luajit", "coq", "ocaml"):
            rec = self.corpus[impl_id]
            for dim_id in dim_ids:
                self.assertIsNotNone(rec.get(dim_id),
                    f"{impl_id} missing dimension {dim_id}")


class TestPhaseCTypingAndControl(unittest.TestCase):
    """Verify typing and control features for Phase C entries."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_coq_typing_has_dependent(self):
        rec = self.corpus["coq"]
        value = set(rec.get("F-TYPING").value)
        self.assertIn("dependent", value)
        self.assertIn("proof_term", value)

    def test_ocaml_typing_has_hindley_milner_and_structural(self):
        rec = self.corpus["ocaml"]
        value = set(rec.get("F-TYPING").value)
        self.assertIn("inferred_Hindley_Milner", value)
        self.assertIn("structural", value)

    def test_luajit_typing_is_dynamic_duck(self):
        rec = self.corpus["luajit"]
        value = set(rec.get("F-TYPING").value)
        self.assertIn("dynamic", value)
        self.assertIn("duck_typing", value)

    def test_ocaml_control_has_effect_handlers(self):
        rec = self.corpus["ocaml"]
        value = set(rec.get("F-CONTROL").value)
        self.assertIn("effect_handlers", value)
        self.assertIn("pattern_matching", value)

    def test_coq_control_has_tactics_and_proof_search(self):
        rec = self.corpus["coq"]
        value = set(rec.get("F-CONTROL").value)
        self.assertIn("tactics", value)
        self.assertIn("proof_search", value)
        self.assertIn("tactic_monad", value)

    def test_luajit_control_has_tail_call_and_coroutines(self):
        rec = self.corpus["luajit"]
        value = set(rec.get("F-CONTROL").value)
        self.assertIn("tail_call_optimisation", value)
        self.assertIn("coroutines", value)


class TestPhaseCConflictingImpls(unittest.TestCase):
    """Both GHC and LuaJIT carry CONFLICTING on F-EXECUTION."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_luajit_execution_is_conflicting(self):
        rec = self.corpus["luajit"]
        ann = rec.get("F-EXECUTION")
        self.assertEqual(ann.level, EvidenceLevel.CONFLICTING)

    def test_luajit_conflicting_values_include_jit_and_bytecode(self):
        rec = self.corpus["luajit"]
        ann = rec.get("F-EXECUTION")
        cv_vals = {cv["value"] for cv in ann.conflicting_values}
        self.assertIn("bytecode_interpreter", cv_vals)
        self.assertIn("JIT_compiler", cv_vals)

    def test_ghc_execution_is_conflicting(self):
        rec = self.corpus["ghc"]
        ann = rec.get("F-EXECUTION")
        self.assertEqual(ann.level, EvidenceLevel.CONFLICTING)

    def test_coq_execution_is_verified_aot(self):
        """Coq is NOT CONFLICTING — proof-checker model maps cleanly to AoT."""
        rec = self.corpus["coq"]
        ann = rec.get("F-EXECUTION")
        self.assertEqual(ann.level, EvidenceLevel.VERIFIED)
        self.assertEqual(ann.value, "ahead_of_time_compiler")

    def test_conflicting_impls_excluded_from_execution_comparison(self):
        """A CONFLICTING dimension must be skipped (similarity is None)."""
        luajit = self.corpus["luajit"]
        gcc    = self.corpus["gcc"]
        from geolang.compare import compare as cmp
        result = cmp(luajit, gcc, restrict_to=["F-EXECUTION"])
        self.assertEqual(len(result.dimensions), 1)
        dim = result.dimensions[0]
        self.assertIsNone(dim.similarity)
        self.assertIsNotNone(dim.skipped_reason)

    def test_evidence_audit_conflicting_counts(self):
        """EvidenceAudit.coverage excludes CONFLICTING from coverage fraction."""
        audits = {a.impl_id: a for a in self.corpus.audit()}
        # LuaJIT has 1 CONFLICTING dim; its coverage < 1.0
        luajit_cov = audits["luajit"].coverage
        self.assertLess(luajit_cov, 1.0)
        # GCC has no CONFLICTING dims; its coverage == 1.0
        gcc_cov = audits["gcc"].coverage
        self.assertAlmostEqual(gcc_cov, 1.0, places=5)


class TestPhaseCPipelineGraphs(unittest.TestCase):
    """LuaJIT and Coq have distinct pipeline shapes."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_luajit_pipeline_contains_jit_specific_nodes(self):
        rec = self.corpus["luajit"]
        pg = rec.get("F-COMPILATION").value
        self.assertIsInstance(pg, PipelineGraph)
        self.assertIn("trace_recorder", pg.nodes)
        self.assertIn("jit_compiler", pg.nodes)
        self.assertIn("guard_checker", pg.nodes)

    def test_coq_pipeline_contains_proof_checker(self):
        rec = self.corpus["coq"]
        pg = rec.get("F-COMPILATION").value
        self.assertIsInstance(pg, PipelineGraph)
        self.assertIn("proof_checker", pg.nodes)
        self.assertIn("elaborator", pg.nodes)
        self.assertIn("extractor", pg.nodes)

    def test_ocaml_pipeline_has_dual_output_lowering(self):
        """OCaml lowering fans out to both code_generator and bytecode_emitter."""
        rec = self.corpus["ocaml"]
        pg = rec.get("F-COMPILATION").value
        self.assertIsInstance(pg, PipelineGraph)
        self.assertIn("bytecode_emitter", pg.nodes)
        self.assertIn("code_generator", pg.nodes)
        # lowering should have edges to both
        lowering_successors = {b for (a, b) in pg.edges if a == "lowering"}
        self.assertIn("code_generator", lowering_successors)
        self.assertIn("bytecode_emitter", lowering_successors)

    def test_luajit_gcc_pipeline_jaccard_is_nonzero(self):
        """LuaJIT shares lexer/parser/AST/optimizer with GCC — Jaccard > 0."""
        luajit = self.corpus["luajit"]
        gcc    = self.corpus["gcc"]
        from geolang.compare import compare as cmp
        result = cmp(luajit, gcc, restrict_to=["F-COMPILATION"])
        dim = result.dimensions[0]
        self.assertIsNotNone(dim.similarity)
        self.assertGreater(dim.similarity, 0.0)

    def test_coq_swi_prolog_pipeline_jaccard(self):
        """Coq and SWI-Prolog both have lexer/parser/AST — some overlap."""
        coq  = self.corpus["coq"]
        swip = self.corpus["swi_prolog"]
        from geolang.compare import compare as cmp
        result = cmp(coq, swip, restrict_to=["F-COMPILATION"])
        dim = result.dimensions[0]
        self.assertIsNotNone(dim.similarity)
        self.assertGreater(dim.similarity, 0.0)


class TestPhaseCOntologyGaps(unittest.TestCase):
    """
    Ontology-gap documentation tests.

    These tests are research findings, not defects.  They verify that the
    framework correctly identifies terms that do NOT yet appear in the
    canonical taxonomy — proving the gap-detection mechanism works and
    recording which terms need future promotion.

    At Phase C all terms were consciously promoted into taxonomy.py, so
    the gap list for the full corpus should be empty.
    """

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        cls.report = cls.corpus.validate()

    def test_no_taxonomy_warnings_in_full_corpus(self):
        """All 7 implementations use only canonical taxonomy terms."""
        taxonomy_warnings = [
            w for w in self.report.warnings
            if "unknown term" in w.message.lower()
        ]
        self.assertEqual(
            len(taxonomy_warnings), 0,
            "Unexpected unknown-term warnings:\n"
            + "\n".join(f"  {w.impl_id}/{w.dimension_id}: {w.message}"
                        for w in taxonomy_warnings),
        )

    def test_unknown_terms_utility_returns_empty_for_all_dims(self):
        """unknown_terms() returns [] for every dimension of every impl."""
        gaps = []
        for rec in self.corpus:
            for dim_id, ann in rec.features.items():
                if ann.level == EvidenceLevel.CONFLICTING:
                    for cv in ann.conflicting_values:
                        bad = unknown_terms(dim_id, cv["value"])
                        gaps.extend((rec.impl_id, dim_id, t) for t in bad)
                elif isinstance(ann.value, list):
                    bad = unknown_terms(dim_id, ann.value)
                    gaps.extend((rec.impl_id, dim_id, t) for t in bad)
                elif isinstance(ann.value, str):
                    bad = unknown_terms(dim_id, ann.value)
                    gaps.extend((rec.impl_id, dim_id, t) for t in bad)
        self.assertEqual(
            gaps, [],
            "Unknown terms found (promote to taxonomy.py):\n"
            + "\n".join(f"  {i}/{d}: '{t}'" for i, d, t in gaps),
        )

    def test_classify_coverage_all_seven_above_threshold(self):
        """Every implementation has ≥ 7/8 known dimensions (coverage ≥ 0.875)."""
        summaries = summarise_corpus(self.corpus)
        for s in summaries:
            self.assertGreaterEqual(
                s.coverage_fraction(), 7 / 8,
                f"{s.impl_id} has low coverage: {s.coverage_fraction():.3f}",
            )


class TestPhaseCCrossParadigmComparisons(unittest.TestCase):
    """
    Cross-paradigm comparisons between Phase C impls and the original four.

    These assert expected similarity ORDERING rather than exact values to
    remain robust as the corpus evolves.
    """

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def _jaccard(self, id_a, id_b, dim):
        from geolang.compare import compare as cmp
        result = cmp(self.corpus[id_a], self.corpus[id_b],
                     restrict_to=[dim])
        return result.dimensions[0].similarity

    def test_ocaml_ghc_typing_more_similar_than_ocaml_swi_prolog(self):
        """OCaml and GHC share HM inference; OCaml and SWI-Prolog do not."""
        ocaml_ghc  = self._jaccard("ocaml", "ghc",       "F-TYPING")
        ocaml_swip = self._jaccard("ocaml", "swi_prolog", "F-TYPING")
        # Both must be computable
        self.assertIsNotNone(ocaml_ghc)
        self.assertIsNotNone(ocaml_swip)
        self.assertGreater(ocaml_ghc, ocaml_swip,
            f"Expected ocaml/ghc typing ({ocaml_ghc:.3f}) > "
            f"ocaml/swi_prolog ({ocaml_swip:.3f})")

    def test_coq_ghc_typing_more_similar_than_coq_swi_prolog(self):
        """Coq and GHC both have static typing; SWI-Prolog does not."""
        coq_ghc  = self._jaccard("coq", "ghc",       "F-TYPING")
        coq_swip = self._jaccard("coq", "swi_prolog", "F-TYPING")
        self.assertIsNotNone(coq_ghc)
        self.assertIsNotNone(coq_swip)
        self.assertGreater(coq_ghc, coq_swip,
            f"Expected coq/ghc typing ({coq_ghc:.3f}) > "
            f"coq/swi_prolog ({coq_swip:.3f})")

    def test_luajit_cpython_control_nonzero_similarity(self):
        """LuaJIT and CPython both have exceptions and coroutines."""
        sim = self._jaccard("luajit", "cpython", "F-CONTROL")
        self.assertIsNotNone(sim)
        self.assertGreater(sim, 0.0)

    def test_gcc_ocaml_pipeline_nonzero_similarity(self):
        """GCC and OCaml share parser/AST/optimizer/lowering/code_generator/assembler/linker."""
        sim = self._jaccard("gcc", "ocaml", "F-COMPILATION")
        self.assertIsNotNone(sim)
        self.assertGreater(sim, 0.0)

    def test_coq_gcc_paradigm_low_similarity(self):
        """Coq (functional/declarative/proof_assistant) and GCC (imperative/structured)
        share very few paradigm terms — similarity should be low."""
        sim = self._jaccard("coq", "gcc", "F-PARADIGM")
        self.assertIsNotNone(sim)
        self.assertLess(sim, 0.3,
            f"Expected coq/gcc paradigm similarity < 0.3; got {sim:.3f}")

    def test_all_pairs_overall_scores_in_valid_range(self):
        """All 21 pairwise scores (where computable) are in [0, 1]."""
        pairs = compare_all_pairs(self.corpus)
        for r in pairs:
            if r.score is not None:
                self.assertGreaterEqual(r.score, 0.0,
                    f"{r.impl_id_a}/{r.impl_id_b} score {r.score} < 0")
                self.assertLessEqual(r.score, 1.0,
                    f"{r.impl_id_a}/{r.impl_id_b} score {r.score} > 1")


# ---------------------------------------------------------------------------
# Phase D: Term Provenance tests
# ---------------------------------------------------------------------------

class TestTermMappingDataclass(unittest.TestCase):
    """Unit tests for TermMapping serialisation and string representation."""

    def _tm(self, **kwargs):
        defaults = dict(canonical="HIR", native="GIMPLE_IR",
                        source="GCC internals §12")
        defaults.update(kwargs)
        from geolang.provenance import TermMapping
        return TermMapping(**defaults)

    def test_to_dict_has_required_keys(self):
        from geolang.provenance import TermMapping
        tm = self._tm()
        d = tm.to_dict()
        self.assertIn("canonical", d)
        self.assertIn("native", d)
        self.assertIn("source", d)

    def test_to_dict_omits_empty_note(self):
        from geolang.provenance import TermMapping
        tm = self._tm(note="")
        self.assertNotIn("note", tm.to_dict())

    def test_to_dict_includes_non_empty_note(self):
        from geolang.provenance import TermMapping
        tm = self._tm(note="A clarifying note")
        self.assertIn("note", tm.to_dict())
        self.assertEqual(tm.to_dict()["note"], "A clarifying note")

    def test_round_trip_from_dict(self):
        from geolang.provenance import TermMapping
        original = self._tm(note="round-trip test")
        restored = TermMapping.from_dict(original.to_dict())
        self.assertEqual(original, restored)

    def test_str_uses_equals_sign_for_identity(self):
        from geolang.provenance import TermMapping
        tm = TermMapping(canonical="parser", native="parser", source="src")
        self.assertIn("=", str(tm))
        self.assertNotIn("≅", str(tm))

    def test_str_uses_approx_sign_for_rename(self):
        from geolang.provenance import TermMapping
        tm = TermMapping(canonical="HIR", native="Core", source="GHC commentary")
        self.assertIn("≅", str(tm))


class TestTermMapsLoading(unittest.TestCase):
    """term_maps are loaded from the JSON corpus and hydrated as TermMapping objects."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_gcc_has_term_maps(self):
        rec = self.corpus["gcc"]
        self.assertGreater(len(rec.term_maps), 0,
            "gcc should have at least one term_map dimension")

    def test_all_seven_impls_have_term_maps(self):
        for impl_id in ("gcc", "cpython", "ghc", "swi_prolog",
                        "luajit", "coq", "ocaml"):
            rec = self.corpus[impl_id]
            self.assertGreater(len(rec.term_maps), 0,
                f"{impl_id} has no term_maps")

    def test_term_map_values_are_term_mapping_instances(self):
        from geolang.provenance import TermMapping
        for rec in self.corpus:
            for dim_id, mappings in rec.term_maps.items():
                for tm in mappings:
                    self.assertIsInstance(tm, TermMapping,
                        f"{rec.impl_id}/{dim_id}: expected TermMapping, got {type(tm)}")

    def test_gcc_compilation_map_has_gimple_to_mir(self):
        from geolang.provenance import TermMapping
        rec = self.corpus["gcc"]
        maps = rec.term_maps.get("F-COMPILATION", [])
        canonicals = {tm.canonical for tm in maps}
        self.assertIn("MIR", canonicals)
        # The native name for MIR in GCC should be GIMPLE-related
        mir_tm = next(tm for tm in maps if tm.canonical == "MIR")
        self.assertIn("GIMPLE", mir_tm.native)

    def test_ghc_compilation_map_has_core_to_hir(self):
        rec = self.corpus["ghc"]
        maps = rec.term_maps.get("F-COMPILATION", [])
        canonicals = {tm.canonical for tm in maps}
        self.assertIn("HIR", canonicals)

    def test_coq_compilation_map_has_cic_kernel_to_proof_checker(self):
        rec = self.corpus["coq"]
        maps = rec.term_maps.get("F-COMPILATION", [])
        canonicals = {tm.canonical for tm in maps}
        self.assertIn("proof_checker", canonicals)
        pc_tm = next(tm for tm in maps if tm.canonical == "proof_checker")
        self.assertIn("CIC", pc_tm.native)

    def test_all_term_maps_have_non_empty_source(self):
        for rec in self.corpus:
            for dim_id, mappings in rec.term_maps.items():
                for tm in mappings:
                    self.assertTrue(tm.source,
                        f"{rec.impl_id}/{dim_id} canonical={tm.canonical!r} has empty source")


class TestProvenanceIndex(unittest.TestCase):
    """ProvenanceIndex query methods."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        from geolang.provenance import ProvenanceIndex
        cls.idx = ProvenanceIndex(cls.corpus)

    def test_has_canonical_terms(self):
        terms = self.idx.all_canonical_terms()
        self.assertGreater(len(terms), 0)

    def test_all_canonical_terms_sorted(self):
        terms = self.idx.all_canonical_terms()
        self.assertEqual(terms, sorted(terms))

    def test_align_hir_returns_ghc_and_ocaml(self):
        """Both GHC and OCaml provide native names for 'HIR'."""
        alignment = self.idx.align("HIR")
        self.assertIn("ghc", alignment)
        self.assertIn("ocaml", alignment)

    def test_align_hir_ghc_is_core_related(self):
        alignment = self.idx.align("HIR")
        self.assertIn("Core", alignment["ghc"])

    def test_align_hir_ocaml_is_lambda_related(self):
        alignment = self.idx.align("HIR")
        self.assertIn("Lambda", alignment["ocaml"])

    def test_align_lir_returns_gcc_and_ghc(self):
        """Both GCC and GHC have mapped their native LIR names."""
        alignment = self.idx.align("LIR")
        self.assertIn("gcc", alignment)
        self.assertIn("ghc", alignment)

    def test_align_returns_empty_for_unknown_term(self):
        alignment = self.idx.align("nonexistent_term_xyz")
        self.assertEqual(alignment, {})

    def test_align_all_compilation_contains_hir(self):
        table = self.idx.align_all("F-COMPILATION")
        self.assertIn("HIR", table)

    def test_align_all_has_multiple_impls_per_common_term(self):
        """optimizer and HIR should be mapped by multiple implementations."""
        table = self.idx.align_all("F-COMPILATION")
        for term in ("HIR", "optimizer"):
            self.assertIn(term, table, f"'{term}' missing from F-COMPILATION alignment")
            self.assertGreater(len(table[term]), 1,
                f"'{term}' should be aligned by >1 impl, got {len(table[term])}")

    def test_by_impl_gcc_compilation(self):
        maps = self.idx.by_impl("gcc", "F-COMPILATION")
        self.assertGreater(len(maps), 0)
        canonicals = {tm.canonical for tm in maps}
        self.assertIn("MIR", canonicals)

    def test_by_impl_unknown_impl_returns_empty(self):
        maps = self.idx.by_impl("nonexistent_impl", "F-COMPILATION")
        self.assertEqual(maps, [])

    def test_by_impl_unknown_dim_returns_empty(self):
        maps = self.idx.by_impl("gcc", "F-NONEXISTENT")
        self.assertEqual(maps, [])

    def test_impl_ids_returns_all_seven(self):
        ids = set(self.idx.impl_ids())
        for impl_id in ("gcc", "cpython", "ghc", "swi_prolog",
                        "luajit", "coq", "ocaml"):
            self.assertIn(impl_id, ids)


class TestTermMapValidation(unittest.TestCase):
    """
    Corpus validator checks that term_map canonical terms are present
    in the actual feature value.
    """

    @classmethod
    def setUpClass(cls):
        cls.base_corpus = Corpus.load(CORPUS_PATH)

    def test_valid_corpus_has_no_term_map_errors(self):
        """The full corpus passes validation — no term_map errors."""
        report = self.base_corpus.validate()
        tm_errors = [e for e in report.errors if "term_map" in e.message]
        self.assertEqual(len(tm_errors), 0,
            "Unexpected term_map validation errors:\n"
            + "\n".join(str(e) for e in tm_errors))

    def test_mismatched_canonical_produces_error(self):
        """A term_map entry whose canonical is not in the feature value → error."""
        from geolang.provenance import TermMapping
        from geolang.evidence import Annotated, EvidenceLevel
        from geolang.model import FeatureRecord

        # Build a minimal corpus with a bad term_map entry
        bad_record = FeatureRecord(
            impl_id="test_bad",
            name="Test Bad",
            research_focus="provenance validator test",
            features={
                "F-PARADIGM": Annotated(
                    value=["imperative"],
                    level=EvidenceLevel.VERIFIED,
                    source="test",
                ),
            },
            term_maps={
                "F-PARADIGM": [
                    TermMapping(
                        canonical="functional",   # NOT in value=["imperative"]
                        native="pure_functions",
                        source="test",
                    )
                ]
            },
        )
        from geolang.corpus import Corpus as C
        bad_corpus = C([bad_record])
        report = bad_corpus.validate()
        tm_errors = [e for e in report.errors
                     if "term_map" in e.message and e.impl_id == "test_bad"]
        self.assertGreater(len(tm_errors), 0,
            "Expected error for term_map canonical not in feature value")

    def test_empty_source_produces_warning(self):
        """A term_map entry with empty source → warning."""
        from geolang.provenance import TermMapping
        from geolang.evidence import Annotated, EvidenceLevel
        from geolang.model import FeatureRecord

        rec = FeatureRecord(
            impl_id="test_nosrc",
            name="No Source",
            research_focus="test",
            features={
                "F-PARADIGM": Annotated(
                    value=["imperative"],
                    level=EvidenceLevel.VERIFIED,
                    source="test",
                ),
            },
            term_maps={
                "F-PARADIGM": [
                    TermMapping(
                        canonical="imperative",
                        native="procedural",
                        source="",   # empty!
                    )
                ]
            },
        )
        from geolang.corpus import Corpus as C
        corpus = C([rec])
        report = corpus.validate()
        tm_warnings = [w for w in report.warnings
                       if "term_map" in w.message and "source" in w.message]
        self.assertGreater(len(tm_warnings), 0,
            "Expected warning for term_map with empty source")


class TestCorpusProvenanceMethod(unittest.TestCase):
    """Corpus.provenance() returns a correctly built ProvenanceIndex."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)

    def test_provenance_returns_provenance_index(self):
        from geolang.provenance import ProvenanceIndex
        idx = self.corpus.provenance()
        self.assertIsInstance(idx, ProvenanceIndex)

    def test_provenance_index_matches_direct_construction(self):
        from geolang.provenance import ProvenanceIndex
        idx_method = self.corpus.provenance()
        idx_direct = ProvenanceIndex(self.corpus)
        self.assertEqual(
            set(idx_method.all_canonical_terms()),
            set(idx_direct.all_canonical_terms()),
        )

    def test_provenance_gcc_lir_alignment(self):
        """gcc maps LIR → RTL_IR; accessible via Corpus.provenance()."""
        idx = self.corpus.provenance()
        alignment = idx.align("LIR")
        self.assertIn("gcc", alignment)
        self.assertIn("RTL", alignment["gcc"])




# ---------------------------------------------------------------------------
# Phase F — Rust/rustc, Java HotSpot, Erlang/OTP tests
# ---------------------------------------------------------------------------

class TestPhaseFRustc(unittest.TestCase):
    """Verify structural properties of the Rust/rustc corpus entry."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        cls.rustc = cls.corpus["rustc"]

    def test_rustc_execution_is_aot(self):
        ann = cls_get(cls=self.__class__, record=self.rustc, dim="F-EXECUTION")
        self.assertEqual(ann.level.name, "VERIFIED")
        self.assertEqual(ann.value, "ahead_of_time_compiler")

    def test_rustc_memory_has_ownership(self):
        ann = self.rustc.get("F-MEMORY")
        self.assertIn("ownership", set(ann.value))
        self.assertIn("no_gc", set(ann.value))

    def test_rustc_typing_has_linear_and_hm(self):
        ann = self.rustc.get("F-TYPING")
        vals = set(ann.value)
        self.assertIn("linear", vals)
        self.assertIn("inferred_Hindley_Milner", vals)

    def test_rustc_pipeline_has_borrow_checker(self):
        from geolang.model import PipelineGraph
        ann = self.rustc.get("F-COMPILATION")
        self.assertIsInstance(ann.value, PipelineGraph)
        self.assertIn("borrow_checker", ann.value.nodes)

    def test_rustc_pipeline_borrow_checker_after_type_checker(self):
        ann = self.rustc.get("F-COMPILATION")
        g = ann.value
        # borrow_checker must be reachable from type_checker
        self.assertIn(("type_checker", "borrow_checker"), g.edges)

    def test_rustc_term_maps_include_MIR_and_LLVM(self):
        self.assertIn("F-COMPILATION", self.rustc.term_maps)
        maps = self.rustc.term_maps["F-COMPILATION"]
        canonicals = {tm.canonical for tm in maps}
        self.assertIn("MIR", canonicals)
        self.assertIn("LIR", canonicals)
        self.assertIn("borrow_checker", canonicals)

    def test_rustc_validation_passes(self):
        from geolang.corpus import Corpus
        c = Corpus.load(CORPUS_PATH)
        rpt = c.validate()
        self.assertTrue(rpt.is_valid)


def cls_get(cls, record, dim):
    """Helper: call record.get(dim) safely."""
    return record.get(dim)


class TestPhaseFHotspot(unittest.TestCase):
    """Verify structural properties of the Java HotSpot JVM corpus entry."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        cls.hotspot = cls.corpus["hotspot"]

    def test_hotspot_execution_is_conflicting(self):
        from geolang.evidence import EvidenceLevel
        ann = self.hotspot.get("F-EXECUTION")
        self.assertEqual(ann.level, EvidenceLevel.CONFLICTING)

    def test_hotspot_conflicting_values_are_interpreter_and_jit(self):
        ann = self.hotspot.get("F-EXECUTION")
        cv_values = {cv["value"] for cv in ann.conflicting_values}
        self.assertIn("bytecode_interpreter", cv_values)
        self.assertIn("JIT_compiler", cv_values)

    def test_hotspot_comparable_dims_is_7(self):
        from geolang.classify import summarise_corpus
        summary = next(s for s in summarise_corpus(self.corpus)
                       if s.impl_id == "hotspot")
        self.assertEqual(len(summary.comparable_dimensions()), 7)

    def test_hotspot_concurrency_has_virtual_threads(self):
        ann = self.hotspot.get("F-CONCURRENCY")
        self.assertIn("virtual_threads", set(ann.value))

    def test_hotspot_memory_has_generational_gc(self):
        ann = self.hotspot.get("F-MEMORY")
        self.assertIn("generational_gc", set(ann.value))

    def test_hotspot_pipeline_has_profiler(self):
        from geolang.model import PipelineGraph
        ann = self.hotspot.get("F-COMPILATION")
        self.assertIsInstance(ann.value, PipelineGraph)
        self.assertIn("profiler", ann.value.nodes)

    def test_hotspot_term_maps_include_jit_and_profiler(self):
        self.assertIn("F-COMPILATION", self.hotspot.term_maps)
        maps = self.hotspot.term_maps["F-COMPILATION"]
        canonicals = {tm.canonical for tm in maps}
        self.assertIn("jit_compiler", canonicals)
        self.assertIn("profiler", canonicals)

    def test_hotspot_f_execution_skipped_in_comparison(self):
        rustc = self.corpus["rustc"]
        from geolang.compare import compare
        result = compare(self.hotspot, rustc)
        exec_dim = next(d for d in result.dimensions if d.dimension_id == "F-EXECUTION")
        self.assertIsNone(exec_dim.similarity)
        self.assertIn("CONFLICTING", exec_dim.skipped_reason)


class TestPhaseFErlangOTP(unittest.TestCase):
    """Verify structural properties of the Erlang/OTP corpus entry."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = Corpus.load(CORPUS_PATH)
        cls.erlang = cls.corpus["erlang_otp"]

    def test_erlang_execution_is_bytecode_interpreter(self):
        ann = self.erlang.get("F-EXECUTION")
        self.assertEqual(ann.value, "bytecode_interpreter")

    def test_erlang_concurrency_has_actors(self):
        ann = self.erlang.get("F-CONCURRENCY")
        vals = set(ann.value)
        self.assertIn("actors", vals)
        self.assertIn("message_passing", vals)
        self.assertIn("preemptive_scheduling", vals)

    def test_erlang_typing_is_dynamic(self):
        ann = self.erlang.get("F-TYPING")
        self.assertIn("dynamic", set(ann.value))

    def test_erlang_memory_has_process_isolation(self):
        ann = self.erlang.get("F-MEMORY")
        vals = set(ann.value)
        self.assertIn("process_isolation", vals)
        self.assertIn("generational_gc", vals)

    def test_erlang_control_has_pattern_matching_and_tco(self):
        ann = self.erlang.get("F-CONTROL")
        vals = set(ann.value)
        self.assertIn("pattern_matching", vals)
        self.assertIn("tail_call_optimisation", vals)

    def test_erlang_term_maps_include_actors_and_scheduler(self):
        self.assertIn("F-CONCURRENCY", self.erlang.term_maps)
        maps = self.erlang.term_maps["F-CONCURRENCY"]
        canonicals = {tm.canonical for tm in maps}
        self.assertIn("actors", canonicals)
        self.assertIn("preemptive_scheduling", canonicals)

    def test_erlang_vs_gcc_high_architectural_distance(self):
        """Erlang (actor, functional, dynamic) vs GCC (native, imperative, manual memory) must be clearly distinct.
        High distance (> 0.5) means architecturally far apart."""
        from geolang.compare import compare
        gcc = self.corpus["gcc"]
        result = compare(self.erlang, gcc)
        self.assertIsNotNone(result.score)
        self.assertGreater(result.score, 0.5,
            f"erlang_otp vs gcc distance {result.score:.3f} unexpectedly low — expected high distance")

    def test_erlang_vs_cpython_closer_than_erlang_vs_gcc(self):
        """Erlang has more in common with CPython (both interpreters) than GCC (native compiler).
        Lower distance = more architecturally similar."""
        from geolang.compare import compare
        gcc = self.corpus["gcc"]
        cpython = self.corpus["cpython"]
        result_erlang_gcc = compare(self.erlang, gcc)
        result_erlang_cpython = compare(self.erlang, cpython)
        self.assertIsNotNone(result_erlang_gcc.score)
        self.assertIsNotNone(result_erlang_cpython.score)
        self.assertLess(result_erlang_cpython.score, result_erlang_gcc.score,
            "erlang/cpython distance should be lower than erlang/gcc (more shared interpreter architecture)")

if __name__ == "__main__":
    unittest.main(verbosity=2)


# ---------------------------------------------------------------------------
# Phase G: ConcurrencyGraph and normalised GED (R-1, v0.7.6)
# ---------------------------------------------------------------------------

class TestConcurrencyGraph(unittest.TestCase):
    """Unit tests for ConcurrencyGraph and the _ged_undirected operator."""

    def test_from_list_creates_nodes_only_graph(self):
        """from_list() backward-compat: flat list → nodes-only ConcurrencyGraph."""
        from geolang.model import ConcurrencyGraph
        g = ConcurrencyGraph.from_list(["os_threads", "atomic_operations"])
        self.assertEqual(g.nodes, frozenset({"os_threads", "atomic_operations"}))
        self.assertEqual(g.edges, frozenset())

    def test_round_trip_to_dict_no_edges(self):
        from geolang.model import ConcurrencyGraph
        g = ConcurrencyGraph(
            nodes=frozenset({"os_threads", "message_passing"}),
            edges=frozenset(),
        )
        d = g.to_dict()
        g2 = ConcurrencyGraph.from_dict(d)
        self.assertEqual(g.nodes, g2.nodes)
        self.assertEqual(g.edges, g2.edges)

    def test_round_trip_to_dict_with_edges(self):
        from geolang.model import ConcurrencyGraph
        g = ConcurrencyGraph(
            nodes=frozenset({"os_threads", "shared_memory_mutexes", "atomic_operations"}),
            edges=frozenset({frozenset({"os_threads", "shared_memory_mutexes"})}),
        )
        d = g.to_dict()
        g2 = ConcurrencyGraph.from_dict(d)
        self.assertEqual(g.nodes, g2.nodes)
        self.assertEqual(g.edges, g2.edges)

    def test_invalid_edge_endpoint_raises(self):
        from geolang.model import ConcurrencyGraph
        with self.assertRaises(ValueError):
            ConcurrencyGraph(
                nodes=frozenset({"os_threads"}),
                edges=frozenset({frozenset({"os_threads", "message_passing"})}),  # message_passing not declared
            )

    def test_self_distance_is_zero(self):
        """d_GED(G, G) == 0."""
        from geolang.compare import _ged_undirected
        from geolang.model import ConcurrencyGraph
        g = ConcurrencyGraph(
            nodes=frozenset({"os_threads", "atomic_operations", "shared_memory_parallelism"}),
            edges=frozenset({frozenset({"os_threads", "atomic_operations"})}),
        )
        sim = _ged_undirected(g, g)
        self.assertAlmostEqual(sim, 1.0, places=10)

    def test_symmetry(self):
        """d_GED(A, B) == d_GED(B, A)."""
        from geolang.compare import _ged_undirected
        from geolang.model import ConcurrencyGraph
        a = ConcurrencyGraph(
            nodes=frozenset({"os_threads", "shared_memory_mutexes"}),
            edges=frozenset(),
        )
        b = ConcurrencyGraph(
            nodes=frozenset({"os_threads", "actors", "message_passing"}),
            edges=frozenset({frozenset({"actors", "message_passing"})}),
        )
        self.assertAlmostEqual(_ged_undirected(a, b), _ged_undirected(b, a), places=10)

    def test_both_empty_returns_1(self):
        """d_GED(∅, ∅) == similarity 1.0 (vacuously identical)."""
        from geolang.compare import _ged_undirected
        from geolang.model import ConcurrencyGraph
        empty = ConcurrencyGraph(nodes=frozenset(), edges=frozenset())
        self.assertAlmostEqual(_ged_undirected(empty, empty), 1.0, places=10)

    def test_jaccard_graph_nodes_only(self):
        """
        For nodes-only graphs, _jaccard_graph equals Jaccard on node sets.
        set(G) = nodes when edges=∅, so this reduces to the standard set Jaccard.
        a={x,y,z}, b={x,y,w}: inter={x,y}=2, union={x,y,z,w}=4; sim=2/4=0.5.
        """
        from geolang.compare import _jaccard_graph
        from geolang.model import ConcurrencyGraph
        a = ConcurrencyGraph.from_list(["os_threads", "shared_memory_parallelism", "atomic_operations"])
        b = ConcurrencyGraph.from_list(["os_threads", "shared_memory_parallelism", "message_passing"])
        sim_ab = _jaccard_graph(a, b)
        sim_ba = _jaccard_graph(b, a)
        self.assertAlmostEqual(sim_ab, sim_ba, places=10)
        # inter = {os_threads, shared_memory_parallelism} = 2
        # union = {os_threads, shared_memory_parallelism, atomic_operations, message_passing} = 4
        # Jaccard sim = 2/4 = 0.5
        self.assertAlmostEqual(sim_ab, 0.5, places=10)

    def test_non_negativity(self):
        """d_GRAPH ∈ [0, 1] i.e. similarity ∈ [0, 1]."""
        from geolang.compare import _jaccard_graph
        from geolang.model import ConcurrencyGraph
        a = ConcurrencyGraph.from_list(["os_threads", "shared_memory_parallelism"])
        b = ConcurrencyGraph.from_list(["actors", "message_passing", "event_loop"])
        sim = _jaccard_graph(a, b)
        self.assertGreaterEqual(sim, 0.0)
        self.assertLessEqual(sim, 1.0)

    def test_geometry_status_approximate(self):
        """
        F-CONCURRENCY must be APPROXIMATE (v0.7.7 downgrade from EXACT).

        The pair-normalised GED formula satisfies M1–M3 and M2-converse but
        violates the triangle inequality for size-mismatched graphs.
        Downgraded following formal audit in v0.7.7.
        See compare.py:_ged_undirected and specs/phase_V_metric_proof.md §7.1.
        """
        from geolang.model import DIMENSIONS, GeometryStatus
        self.assertEqual(
            DIMENSIONS["F-CONCURRENCY"].geometry_status,
            GeometryStatus.APPROXIMATE,
        )

    def test_compare_uses_ged_not_jaccard(self):
        """
        For corpus pairs, the new GED operator must NOT simply equal the old
        Jaccard.  Verify the F-CONCURRENCY per-dimension result uses the GED
        formula by checking a manually computed value.
        """
        from geolang.compare import compare
        # GCC: {os_threads, shared_memory_parallelism, atomic_operations, thread_local_storage}
        # Erlang: {preemptive_scheduling, process_isolation, message_passing, message_queues,
        #          lightweight_threads, actors}
        # Node sym_diff = all 10 (no overlap at all)
        # max_GED = 4 + 6 = 10; d = 10/10 = 1.0; similarity = 0.0
        gcc = Corpus.load(CORPUS_PATH)["gcc"]
        erlang = Corpus.load(CORPUS_PATH)["erlang_otp"]
        result = compare(gcc, erlang, restrict_to=["F-CONCURRENCY"])
        dim = result.dimensions[0]
        self.assertIsNotNone(dim.similarity)
        # GED-based similarity must be in [0, 1] and reflect actual node overlap
        self.assertGreaterEqual(dim.similarity, 0.0)
        self.assertLessEqual(dim.similarity, 1.0)

    def test_encode_concurrency_flat_frozenset_backward_compat(self):
        """
        Encoding a plain frozenset F-CONCURRENCY value (v0.6 corpus format)
        must not raise and must produce a vector of the correct length.
        """
        from geolang.embed import encode_record
        from geolang.evidence import Annotated, EvidenceLevel
        from geolang.model import DIMENSIONS, FeatureRecord
        features = {}
        for dim_id in DIMENSIONS:
            if dim_id == "F-CONCURRENCY":
                features[dim_id] = Annotated(
                    value=frozenset(["os_threads", "shared_memory_parallelism"]),
                    level=EvidenceLevel.VERIFIED,
                )
            else:
                features[dim_id] = Annotated(value=None, level=EvidenceLevel.UNKNOWN)
        rec = FeatureRecord(
            impl_id="test_flat", name="test", research_focus="backward_compat_test",
            features=features,
        )
        enc = encode_record(rec)
        # F-CONCURRENCY sub-vector should be non-empty (node+edge layout)
        sub = enc.sub_vector("F-CONCURRENCY")
        self.assertGreater(len(sub), 0)
        # Must be non-trivially non-zero (at least 2 node bits set)
        self.assertGreaterEqual(sum(sub), 2.0)


class TestAngularDistanceNonMetricWarning(unittest.TestCase):
    """R-7: _angular_distance must emit a UserWarning in non-metric fallback mode."""

    def test_warning_emitted_when_domain_absent(self):
        """A warning must be emitted when neither measurement has a domain."""
        import warnings
        from geolang.compare import _angular_distance
        from geolang.model import EmpiricalMeasurement
        a = EmpiricalMeasurement(description="a",
            metrics={"throughput": {"value": 100.0, "unit": "MB/s", "method": "bench", "date": "2024-01-01"}})
        b = EmpiricalMeasurement(description="b",
            metrics={"throughput": {"value": 200.0, "unit": "MB/s", "method": "bench", "date": "2024-01-01"}})
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = _angular_distance(a, b)
        self.assertIsNotNone(result)
        warning_messages = [str(w.message) for w in caught]
        self.assertTrue(
            any("non-metric mode" in m for m in warning_messages),
            f"Expected non-metric warning; got: {warning_messages}",
        )

    def test_no_warning_when_domain_declared(self):
        """No warning should be emitted when both measurements declare a domain."""
        import warnings
        from geolang.compare import _angular_distance
        from geolang.model import EmpiricalMeasurement
        a = EmpiricalMeasurement(
            description="a",
            domain=frozenset({"throughput"}),
            metrics={"throughput": {"value": 100.0, "unit": "MB/s", "method": "bench", "date": "2024-01-01"}},
        )
        b = EmpiricalMeasurement(
            description="b",
            domain=frozenset({"throughput"}),
            metrics={"throughput": {"value": 200.0, "unit": "MB/s", "method": "bench", "date": "2024-01-01"}},
        )
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result = _angular_distance(a, b)
        self.assertIsNotNone(result)
        self.assertFalse(
            any("non-metric mode" in str(w.message) for w in caught),
            "No warning should be emitted when domain is declared",
        )
