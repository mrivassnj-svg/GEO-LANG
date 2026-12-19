"""
model.py — Feature dimensions, mathematical representations, and FeatureRecord.

GEO-LANG v0.7.5 defines eight feature dimensions.  Each dimension carries a
declared mathematical representation type (Set, Categorical, Relation,
DirectedGraph, Graph, SemanticStructure) which governs how values should be
interpreted and compared.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, FrozenSet, List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .provenance import TermMapping

from .evidence import Annotated, EvidenceLevel


# ---------------------------------------------------------------------------
# PipelineGraph — structured value type for F-COMPILATION
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PipelineGraph:
    """
    A directed graph of compilation pipeline stages.

    Parameters
    ----------
    nodes:
        Frozenset of canonical stage name strings (from taxonomy.F_COMPILATION_STAGES).
    edges:
        Frozenset of (source, destination) string pairs representing directed
        data-flow between stages.  Every node referenced in an edge must
        appear in ``nodes``.

    Example
    -------
    PipelineGraph(
        nodes=frozenset({"tokenizer", "parser", "AST", "bytecode_emitter"}),
        edges=frozenset({("tokenizer", "parser"), ("parser", "AST"),
                         ("AST", "bytecode_emitter")}),
    )
    """

    nodes: FrozenSet[str]
    edges: FrozenSet[Tuple[str, str]]

    def __post_init__(self) -> None:
        # Coerce mutable containers to frozensets for hashability.
        if not isinstance(self.nodes, frozenset):
            object.__setattr__(self, "nodes", frozenset(self.nodes))
        if not isinstance(self.edges, frozenset):
            object.__setattr__(self, "edges", frozenset(
                tuple(e) for e in self.edges
            ))
        # Every edge endpoint must be a declared node.
        for src, dst in self.edges:
            if src not in self.nodes or dst not in self.nodes:
                raise ValueError(
                    f"Edge ({src!r}, {dst!r}) references undeclared node(s). "
                    f"Declared nodes: {sorted(self.nodes)}"
                )

    def to_dict(self) -> dict:
        return {
            "nodes": sorted(self.nodes),
            "edges": sorted([src, dst] for src, dst in self.edges),
        }

    @classmethod
    def from_dict(cls, d: dict) -> "PipelineGraph":
        return cls(
            nodes=frozenset(d["nodes"]),
            edges=frozenset(tuple(e) for e in d.get("edges", [])),
        )

    def __repr__(self) -> str:
        return (
            f"PipelineGraph(nodes={len(self.nodes)}, edges={len(self.edges)})"
        )


# ---------------------------------------------------------------------------
# ConcurrencyGraph — structured value type for F-CONCURRENCY
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ConcurrencyGraph:
    """
    An undirected graph of concurrency primitives for F-CONCURRENCY.

    Parameters
    ----------
    nodes:
        Frozenset of canonical concurrency primitive names
        (from taxonomy.F_CONCURRENCY).
    edges:
        Frozenset of frozenset({src, dst}) two-element sets representing
        undirected interaction relationships between primitives.  Every
        node referenced in an edge must appear in ``nodes``.

    Backward compatibility
    ----------------------
    When a corpus entry stores F-CONCURRENCY as a plain list/frozenset of
    primitive names (the v0.6 flat-set representation), ``from_list`` converts
    it to a nodes-only ConcurrencyGraph (no edges).  The normalised GED over
    a nodes-only graph degenerates to set-Jaccard distance, preserving all
    existing numeric results exactly.

    Distance operator
    -----------------
    d_GRAPH(C_A, C_B) = GED(C_A, C_B) / max_GED(C_A, C_B)

    where GED is the graph edit distance (unit cost for each node or edge
    insertion/deletion) and max_GED = |N_A| + |N_B| + |E_A| + |E_B| is the
    cost of deleting one graph entirely and inserting the other.  This
    normalises d_GRAPH to [0, 1] and is a proper metric (Wagner & Fischer
    1974 extended to graphs).

    For the small graphs in the GEO-LANG corpus (≤ 30 nodes) exact GED is
    computed via a simple symmetric-difference formula:

        GED(G_A, G_B) = |N_A △ N_B| + |E_A △ E_B|

    This is exact when node insertions/deletions and edge insertions/deletions
    each have unit cost and there are no node substitutions (nodes are
    canonical vocabulary strings, so only exact matches count).

    See specs/phase_IV_component_spaces.md §6 for the mathematical treatment.

    Example
    -------
    ConcurrencyGraph(
        nodes=frozenset({"os_threads", "shared_memory_mutexes", "atomic_operations"}),
        edges=frozenset({frozenset({"os_threads", "shared_memory_mutexes"})}),
    )
    """

    nodes: FrozenSet[str]
    edges: FrozenSet[FrozenSet[str]]

    def __post_init__(self) -> None:
        # Coerce mutable containers to frozensets for hashability.
        if not isinstance(self.nodes, frozenset):
            object.__setattr__(self, "nodes", frozenset(self.nodes))
        coerced: FrozenSet[FrozenSet[str]] = frozenset(
            frozenset(e) for e in self.edges
        ) if self.edges else frozenset()
        if coerced != self.edges:
            object.__setattr__(self, "edges", coerced)
        # Every edge endpoint must be a declared node.
        for edge in self.edges:
            edge_list = list(edge)
            if len(edge_list) != 2:
                raise ValueError(
                    f"Each edge must be a 2-element set; got {edge!r}."
                )
            for ep in edge_list:
                if ep not in self.nodes:
                    raise ValueError(
                        f"Edge endpoint {ep!r} is not in declared nodes. "
                        f"Declared nodes: {sorted(self.nodes)}"
                    )

    @classmethod
    def from_list(cls, primitives) -> "ConcurrencyGraph":
        """
        Convert a flat list/frozenset/set of primitive names to a nodes-only graph.

        This is the backward-compatibility constructor for corpus entries that
        store F-CONCURRENCY as a plain frozenset (the v0.6 representation).
        The resulting graph has no edges; GED degenerates to Jaccard on nodes.
        """
        if isinstance(primitives, (frozenset, set, list)):
            return cls(nodes=frozenset(primitives), edges=frozenset())
        if isinstance(primitives, str):
            return cls(nodes=frozenset({primitives}), edges=frozenset())
        return cls(nodes=frozenset(), edges=frozenset())

    def to_dict(self) -> dict:
        d: dict = {"nodes": sorted(self.nodes)}
        if self.edges:
            d["edges"] = sorted(
                sorted(e) for e in self.edges
            )
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "ConcurrencyGraph":
        raw_edges = d.get("edges", [])
        return cls(
            nodes=frozenset(d["nodes"]),
            edges=frozenset(frozenset(e) for e in raw_edges),
        )

    def __repr__(self) -> str:
        return (
            f"ConcurrencyGraph(nodes={len(self.nodes)}, edges={len(self.edges)})"
        )


# ---------------------------------------------------------------------------
# EmpiricalMeasurement — structured value type for EMPIRICAL evidence
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class EmpiricalMeasurement:
    """
    A set of numeric measurements backing an EMPIRICAL feature annotation.

    Each measurement is a named metric with a numeric value, a unit, an
    experimental method description, and an ISO-8601 date.

    Parameters
    ----------
    metrics:
        Dict mapping metric name → Metric namedtuple-like dict with keys:
          "value"  : float
          "unit"   : str   (e.g. "ms", "ratio", "MB/s")
          "method" : str   (brief description of how it was obtained)
          "date"   : str   (ISO-8601 date, e.g. "2024-03-15")
          "source" : str   (optional citation or URL)
    description:
        One-line summary of what this measurement characterises.
    domain:
        Optional declared measurement domain — the canonical set of metric
        names that define the coordinate space for this measurement.  When
        both measurements in a comparison declare a domain, only domain
        metrics are compared (not the arbitrary intersection of their metric
        sets).  This prevents the triangle inequality from being violated by
        shifting comparison domains across different pairs.

        When domain is None, the comparison falls back to the shared-metric
        intersection (backward-compatible with pre-domain records).

        Example: domain=frozenset({"throughput_mb_s", "latency_p99_us"})
        means this measurement always projects onto those two axes regardless
        of what other metrics it may carry.

    Example
    -------
    EmpiricalMeasurement(
        description="GC overhead ratio vs raw mmap allocation",
        domain=frozenset({"alloc_overhead_ratio"}),
        metrics={
            "alloc_overhead_ratio": {
                "value": 2.1,
                "unit": "ratio",
                "method": "mimalloc-bench suite, 10M 64-byte allocs",
                "date": "2024-01-10",
                "source": "https://github.com/daanx/mimalloc-bench",
            }
        },
    )
    """

    description: str
    metrics: Dict[str, Any]
    domain: Optional[FrozenSet[str]] = None

    def metric_names(self) -> List[str]:
        return list(self.metrics.keys())

    def get_value(self, name: str) -> Optional[float]:
        m = self.metrics.get(name)
        return m["value"] if m else None

    def to_dict(self) -> dict:
        d: dict = {
            "description": self.description,
            "metrics": self.metrics,
        }
        if self.domain is not None:
            d["domain"] = sorted(self.domain)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "EmpiricalMeasurement":
        raw_domain = d.get("domain")
        return cls(
            description=d.get("description", ""),
            metrics=d.get("metrics", {}),
            domain=frozenset(raw_domain) if raw_domain is not None else None,
        )

    def __repr__(self) -> str:
        return (
            f"EmpiricalMeasurement({self.description!r}, "
            f"metrics={list(self.metrics.keys())})"
        )


# ---------------------------------------------------------------------------
# Mathematical representation types
# ---------------------------------------------------------------------------

class MathRepr(str, Enum):
    """
    Mathematical structure used to represent a feature dimension's value.

    These are intentionally broad; the corpus populates them with concrete
    domain-specific sub-structures (e.g. a 'Set' of paradigm labels, a
    'DirectedGraph' of pipeline stages).
    """

    SET              = "Set"
    CATEGORICAL      = "Categorical"
    RELATION         = "Relation"
    SET_OR_RELATION  = "Set/Relation"
    GRAPH            = "Graph"
    DIRECTED_GRAPH   = "DirectedGraph"
    SEMANTIC         = "SemanticStructure"


class GeometryStatus(str, Enum):
    """
    Declares whether a dimension's geometric operator is an exact implementation
    of its declared MathRepr or a flat-set approximation retained for practical
    reasons.

    EXACT
        The distance operator fully implements the declared MathRepr and the
        resulting function is a proven metric or pseudo-metric over the full
        space without restriction:
          - SET (F-PARADIGM, F-TYPING, F-MEMORY, F-INTEROP, F-CONTROL): 1 − Jaccard
          - CATEGORICAL (F-EXECUTION): discrete 0/1 metric
          - DIRECTED_GRAPH (F-COMPILATION): 1 − [0.5·Jac_nodes + 0.5·Jac_edges]

    APPROXIMATE
        The distance operator either uses a proxy (flat-set Jaccard in place of
        richer relational or lattice geometry), or is a valid distance function
        with a *restricted* triangle inequality that does not hold universally.

        F-CONCURRENCY (pair-normalised GED): M1 non-negativity, M2 identity,
        M3 symmetry all hold.  The triangle inequality holds for graphs of
        comparable size but is violated by size-mismatched graphs
        (see specs/phase_V_metric_proof.md §7.1 and compare.py:_ged_undirected).
        Treat as pseudo-metric: d_GRAPH(A,B) = 0 iff A = B, but
        d_GRAPH(A,C) ≤ d_GRAPH(A,B) + d_GRAPH(B,C) is not guaranteed universally.

        F-TYPING, F-MEMORY, F-INTEROP, F-CONTROL: flat-set Jaccard proxies.
        Results carry a known approximation error whose magnitude is not yet
        characterised.  Exact relational/lattice operators are planned for v0.8.

        Dimensions with APPROXIMATE status must not be cited as evidence for
        unconditional metric-valid classification results.

    See specs/phase_IV_component_spaces.md for the per-dimension justification.
    """
    EXACT       = "exact"
    APPROXIMATE = "approximate"


# ---------------------------------------------------------------------------
# Feature dimension registry
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FeatureDimension:
    """Metadata descriptor for one feature dimension."""

    id: str                              # e.g. "F-PARADIGM"
    name: str                            # Human-readable name
    math_repr: MathRepr                  # Declared representation type
    description: str = ""
    geometry_status: GeometryStatus = GeometryStatus.APPROXIMATE


# The canonical eight dimensions of GEO-LANG v0.6.
DIMENSIONS: Dict[str, FeatureDimension] = {
    d.id: d for d in [
        FeatureDimension(
            "F-PARADIGM",
            "Paradigm characteristics",
            MathRepr.SET,
            "The set of programming paradigms supported by the implementation.",
            GeometryStatus.EXACT,
        ),
        FeatureDimension(
            "F-EXECUTION",
            "Execution architecture",
            MathRepr.CATEGORICAL,
            "The primary execution model (interpreter, VM, native, etc.).",
            GeometryStatus.EXACT,
        ),
        FeatureDimension(
            "F-TYPING",
            "Type-system characteristics",
            MathRepr.SET_OR_RELATION,
            "Static/dynamic, strong/weak, inferred, gradual, dependent, etc.",
            GeometryStatus.APPROXIMATE,  # relation structure flattened to set
        ),
        FeatureDimension(
            "F-MEMORY",
            "Memory model",
            MathRepr.SET_OR_RELATION,
            "GC discipline, ownership, manual management, stack/heap structure.",
            GeometryStatus.APPROXIMATE,  # relation structure flattened to set
        ),
        FeatureDimension(
            "F-CONCURRENCY",
            "Concurrency model",
            MathRepr.GRAPH,
            "Threading, event loop, actor model, parallelism primitives.",
            GeometryStatus.APPROXIMATE,  # pair-normalised GED (v0.7.6): M1–M3 + M2-converse hold;
                                         # M4 (triangle ineq.) holds in corpus but is violated
                                         # by size-mismatched graphs. Treat as pseudo-metric.
                                         # See specs/phase_V_metric_proof.md §7.1.
        ),
        FeatureDimension(
            "F-INTEROP",
            "Interoperability",
            MathRepr.RELATION,
            "FFI, calling conventions, ABI compatibility, plugin interfaces.",
            GeometryStatus.APPROXIMATE,  # relation structure flattened to set
        ),
        FeatureDimension(
            "F-COMPILATION",
            "Translation pipeline",
            MathRepr.DIRECTED_GRAPH,
            "Stages from source to executable: lexer → parser → IR → codegen …",
            GeometryStatus.EXACT,        # nodes + edges both encoded and compared
        ),
        FeatureDimension(
            "F-CONTROL",
            "Control mechanisms",
            MathRepr.SEMANTIC,
            "Continuations, exceptions, backtracking, coroutines, tail calls.",
            GeometryStatus.APPROXIMATE,  # semantic lattice flattened to set
        ),
    ]
}


# ---------------------------------------------------------------------------
# FeatureRecord — one implementation's full feature profile
# ---------------------------------------------------------------------------

@dataclass
class FeatureRecord:
    """
    Complete evidence-annotated feature profile for one language implementation.

    Parameters
    ----------
    impl_id:
        Short identifier, e.g. ``"gcc"``.
    name:
        Human-readable name, e.g. ``"GCC"``.
    research_focus:
        One-line primary research focus.
    features:
        Mapping from dimension ID → Annotated value.
        A missing key is treated identically to EvidenceLevel.UNKNOWN.
    metadata:
        Free-form key/value store for version, URL, etc.
    term_maps:
        Mapping from dimension ID → list of TermMapping objects that record
        how this implementation's native names were normalised to canonical
        GEO-LANG terms.  Empty by default; populated from corpus JSON.
    """

    impl_id: str
    name: str
    research_focus: str
    features: Dict[str, Annotated] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    term_maps: Dict[str, List[Any]] = field(default_factory=dict)  # List[TermMapping]

    # Convenience -----------------------------------------------------------

    def get(self, dimension_id: str) -> Annotated:
        """Return the Annotated value for a dimension, defaulting to UNKNOWN."""
        return self.features.get(
            dimension_id,
            Annotated(value=None, level=EvidenceLevel.UNKNOWN),
        )

    def dimension_ids(self) -> list[str]:
        return list(DIMENSIONS.keys())

    # Serialisation ---------------------------------------------------------

    def to_dict(self) -> dict:
        d: dict = {
            "impl_id": self.impl_id,
            "name": self.name,
            "research_focus": self.research_focus,
            "metadata": self.metadata,
            "features": {
                k: v.to_dict() for k, v in sorted(self.features.items())
            },
        }
        if self.term_maps:
            d["term_maps"] = {
                dim_id: [tm.to_dict() for tm in mappings]
                for dim_id, mappings in sorted(self.term_maps.items())
            }
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "FeatureRecord":
        from .provenance import TermMapping  # local import avoids circular dep
        features = {}
        for k, v in d.get("features", {}).items():
            ann = Annotated.from_dict(v)
            hydrated_value = ann.value
            # Hydrate F-COMPILATION dict values as PipelineGraph objects.
            if k == "F-COMPILATION" and isinstance(ann.value, dict) and "nodes" in ann.value:
                hydrated_value = PipelineGraph.from_dict(ann.value)
            # Hydrate F-CONCURRENCY dict values as ConcurrencyGraph objects.
            elif k == "F-CONCURRENCY" and isinstance(ann.value, dict) and "nodes" in ann.value:
                hydrated_value = ConcurrencyGraph.from_dict(ann.value)
            # Hydrate EMPIRICAL dict values as EmpiricalMeasurement objects.
            elif (ann.level == EvidenceLevel.EMPIRICAL
                    and isinstance(ann.value, dict)
                    and "metrics" in ann.value):
                hydrated_value = EmpiricalMeasurement.from_dict(ann.value)
            if hydrated_value is not ann.value:
                ann = Annotated(
                    value=hydrated_value,
                    level=ann.level,
                    note=ann.note,
                    source=ann.source,
                    conflicting_values=ann.conflicting_values,
                )
            features[k] = ann
        # Hydrate term_maps
        term_maps: Dict[str, List] = {}
        for dim_id, raw_list in d.get("term_maps", {}).items():
            term_maps[dim_id] = [TermMapping.from_dict(tm) for tm in raw_list]
        return cls(
            impl_id=d["impl_id"],
            name=d["name"],
            research_focus=d.get("research_focus", ""),
            features=features,
            metadata=d.get("metadata", {}),
            term_maps=term_maps,
        )

    def __repr__(self) -> str:
        return f"FeatureRecord(impl_id={self.impl_id!r}, dims={len(self.features)})"
