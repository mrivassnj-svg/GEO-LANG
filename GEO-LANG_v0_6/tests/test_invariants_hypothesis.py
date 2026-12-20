"""
test_invariants_hypothesis.py — INV-29b hypothesis property tests for GEO-LANG.

Separated from test_invariants.py so that the main invariant suite (280 tests,
stdlib-only) is never affected by the presence or absence of `hypothesis`.

This file uses pytest.importorskip at the top level, which causes pytest to
skip this entire file cleanly when hypothesis is not installed — no NameError,
no collection failure, no impact on the other test files.

When hypothesis IS installed (which it is in CI: `pip install pytest hypothesis`)
all four property tests run with 500/300 examples each.

INV-29b target (MILESTONE_v0.8.md):
  "property-based tests using hypothesis with @given strategy for systematic
   discovery of triangle-inequality counter-examples."
"""

from __future__ import annotations

import unittest

import pytest

# Skip this entire file cleanly when hypothesis is not installed.
# pytest.importorskip raises pytest.skip.Exception at module level, which
# causes pytest to record the file as "skipped" rather than "error".
pytest.importorskip(
    "hypothesis",
    reason="hypothesis not installed — skipping INV-29b property tests",
)

from hypothesis import given, settings, HealthCheck
from hypothesis import strategies as st

from geolang.compare import _jaccard_graph as _jac
from geolang.model import ConcurrencyGraph as _CGr
from geolang.taxonomy import get_vocabulary_for_dimension as _gvd

_CONC_VOCAB = list(_gvd("F-CONCURRENCY"))    # ~27 canonical terms
_PAR_VOCAB  = list(_gvd("F-PARADIGM"))       # ~18 canonical terms
_MEM_VOCAB  = list(_gvd("F-MEMORY"))         # ~25 canonical terms


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

def _frozenset_strategy(vocab, max_size=None):
    """Draw a random frozenset of 0–max_size items from vocab."""
    return st.frozensets(
        st.sampled_from(vocab),
        min_size=0,
        max_size=max_size or len(vocab),
    )


@st.composite
def _concurrency_graph_strategy(draw, max_nodes=8):
    """Draw a random ConcurrencyGraph with valid node/edge vocabulary."""
    nodes = draw(_frozenset_strategy(_CONC_VOCAB, max_size=max_nodes))
    edges = frozenset()
    if len(nodes) >= 2:
        node_list = sorted(nodes)
        possible_edges = [
            frozenset({node_list[i], node_list[j]})
            for i in range(len(node_list))
            for j in range(i + 1, len(node_list))
        ]
        if possible_edges:
            edges = draw(st.frozensets(
                st.sampled_from(possible_edges),
                min_size=0,
                max_size=min(len(possible_edges), 6),
            ))
    return _CGr(nodes=nodes, edges=edges)


# ---------------------------------------------------------------------------
# INV-29b test class
# ---------------------------------------------------------------------------

class TestGEDTriangleInequalityHypothesis(unittest.TestCase):
    """
    INV-29b: Hypothesis-based property tests for the triangle inequality.

    Complements the hand-crafted INV-29 adversarial cases in test_invariants.py
    by systematically searching for counter-examples over the full vocabulary
    space.  Hypothesis shrinks any failing case to its minimal form automatically.
    """

    @given(
        a=_concurrency_graph_strategy(),
        b=_concurrency_graph_strategy(),
        c=_concurrency_graph_strategy(),
    )
    @settings(max_examples=500, suppress_health_check=[HealthCheck.too_slow])
    def test_jaccard_graph_triangle_inequality_property(self, a, b, c):
        """
        INV-29b-1: Jaccard combined satisfies M4 for ALL triples of ConcurrencyGraphs.

        d(A,C) <= d(A,B) + d(B,C) for any A, B, C drawn from the vocabulary.

        Covers: empty graphs, single-node graphs, fully overlapping graphs,
        and graphs differing only in edges — the cases that exposed the
        pair-normalised GED failure in v0.7.7.
        """
        d_ab = 1.0 - _jac(a, b)
        d_bc = 1.0 - _jac(b, c)
        d_ac = 1.0 - _jac(a, c)
        self.assertLessEqual(
            d_ac, d_ab + d_bc + 1e-10,
            f"M4 violated: d(A,C)={d_ac:.8f} > d(A,B)+d(B,C)={d_ab+d_bc:.8f}\n"
            f"  A.nodes={sorted(a.nodes)}\n"
            f"  B.nodes={sorted(b.nodes)}\n"
            f"  C.nodes={sorted(c.nodes)}\n"
            f"  A.edges={sorted(str(e) for e in a.edges)}\n"
            f"  B.edges={sorted(str(e) for e in b.edges)}\n"
            f"  C.edges={sorted(str(e) for e in c.edges)}",
        )

    @given(
        a_nodes=_frozenset_strategy(_CONC_VOCAB),
        b_nodes=_frozenset_strategy(_CONC_VOCAB),
        c_nodes=_frozenset_strategy(_CONC_VOCAB),
    )
    @settings(max_examples=500, suppress_health_check=[HealthCheck.too_slow])
    def test_jaccard_graph_nodes_only_triangle_inequality(self, a_nodes, b_nodes, c_nodes):
        """
        INV-29b-2: M4 for node-only ConcurrencyGraphs (no edges).

        Degenerate case where Jaccard combined reduces to plain set-Jaccard.
        Verifies the edge-free case explicitly.
        """
        a = _CGr(nodes=a_nodes, edges=frozenset())
        b = _CGr(nodes=b_nodes, edges=frozenset())
        c = _CGr(nodes=c_nodes, edges=frozenset())
        d_ab = 1.0 - _jac(a, b)
        d_bc = 1.0 - _jac(b, c)
        d_ac = 1.0 - _jac(a, c)
        self.assertLessEqual(
            d_ac, d_ab + d_bc + 1e-10,
            f"M4 (nodes only) violated: d(A,C)={d_ac:.8f} > {d_ab + d_bc:.8f}",
        )

    @given(
        a_nodes=_frozenset_strategy(_PAR_VOCAB),
        b_nodes=_frozenset_strategy(_PAR_VOCAB),
        c_nodes=_frozenset_strategy(_PAR_VOCAB),
    )
    @settings(max_examples=300, suppress_health_check=[HealthCheck.too_slow])
    def test_jaccard_set_paradigm_triangle_inequality(self, a_nodes, b_nodes, c_nodes):
        """
        INV-29b-3: Jaccard distance on F-PARADIGM sets satisfies M4.

        d_SET(S,T) = 1 - Jaccard(S,T) is a metric on finite sets.
        Cross-validates the theoretical result for the concrete F-PARADIGM
        vocabulary (18 canonical terms).
        """
        def _d(s1, s2):
            if not s1 and not s2:
                return 0.0
            return 1.0 - len(s1 & s2) / len(s1 | s2)

        d_ab = _d(a_nodes, b_nodes)
        d_bc = _d(b_nodes, c_nodes)
        d_ac = _d(a_nodes, c_nodes)
        self.assertLessEqual(
            d_ac, d_ab + d_bc + 1e-10,
            f"M4 (F-PARADIGM set Jaccard) violated: "
            f"d(A,C)={d_ac:.8f} > {d_ab + d_bc:.8f}",
        )

    @given(
        a_par=_frozenset_strategy(_PAR_VOCAB),
        b_par=_frozenset_strategy(_PAR_VOCAB),
        c_par=_frozenset_strategy(_PAR_VOCAB),
        a_mem=_frozenset_strategy(_MEM_VOCAB),
        b_mem=_frozenset_strategy(_MEM_VOCAB),
        c_mem=_frozenset_strategy(_MEM_VOCAB),
    )
    @settings(max_examples=300, suppress_health_check=[HealthCheck.too_slow])
    def test_aggregate_hybrid_triangle_inequality_on_shared_domain(
        self, a_par, b_par, c_par, a_mem, b_mem, c_mem
    ):
        """
        INV-29b-4: Aggregate hybrid distance satisfies M4 over Omega*
        for two-dimension records (F-PARADIGM + F-MEMORY).

        Builds three minimal FeatureRecords, computes Omega* (shared active
        domain), and asserts d(A,C) <= d(A,B) + d(B,C) over that domain.
        """
        from geolang.evidence import Annotated, EvidenceLevel
        from geolang.model import DIMENSIONS, FeatureRecord
        from geolang.embed import encode_record, distance as _dist

        def _make(impl_id, par, mem):
            features = {
                dim_id: Annotated(value=None, level=EvidenceLevel.UNKNOWN)
                for dim_id in DIMENSIONS
            }
            if par is not None:
                features["F-PARADIGM"] = Annotated(value=par, level=EvidenceLevel.VERIFIED)
            if mem is not None:
                features["F-MEMORY"] = Annotated(value=mem, level=EvidenceLevel.VERIFIED)
            return FeatureRecord(
                impl_id=impl_id, name=impl_id,
                research_focus="hypothesis_test", features=features,
            )

        enc_a = encode_record(_make("A", a_par, a_mem))
        enc_b = encode_record(_make("B", b_par, b_mem))
        enc_c = encode_record(_make("C", c_par, c_mem))

        # Omega* = dimensions active in ALL three pairs simultaneously
        omega_star = list(
            (set(enc_a.active_dims()) & set(enc_b.active_dims()))
            & (set(enc_b.active_dims()) & set(enc_c.active_dims()))
            & (set(enc_a.active_dims()) & set(enc_c.active_dims()))
        )
        if not omega_star:
            return  # vacuous — no shared active dimensions

        d_ab = _dist(enc_a, enc_b, restrict_to=omega_star)
        d_bc = _dist(enc_b, enc_c, restrict_to=omega_star)
        d_ac = _dist(enc_a, enc_c, restrict_to=omega_star)

        if d_ab is None or d_bc is None or d_ac is None:
            return  # incomparable pair

        self.assertLessEqual(
            d_ac, d_ab + d_bc + 1e-10,
            f"Hybrid M4 violated on Omega*={omega_star}: "
            f"d(A,C)={d_ac:.8f} > d(A,B)+d(B,C)={d_ab + d_bc:.8f}",
        )
