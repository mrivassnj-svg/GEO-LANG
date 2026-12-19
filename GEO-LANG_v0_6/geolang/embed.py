"""
embed.py -- Geometric embedding layer for GEO-LANG v0.7.6.

This module implements the encoding function

    phi : I -> EncodedRecord

that maps an implementation identity record (FeatureRecord) to an EncodedRecord
containing a numeric feature vector, a per-dimension evidence-state mask, and
a coordinate schema.

v0.7.6 STATUS
-------------
make_vocabulary, validate_weights, validate_terms  -- IMPLEMENTED
encode_set, encode_categorical, encode_pipeline    -- IMPLEMENTED
encode_concurrency                                 -- IMPLEMENTED (normalised GED, v0.7.6)
encode_record                                      -- IMPLEMENTED
distance                                           -- IMPLEMENTED (Jaccard / GED / angular, schema-checked)
coverage, project                                  -- IMPLEMENTED

Design rules (see specs/phase_I_missing_data.md §4,
               specs/phase_V_missing_data_counterexamples.md §7)
-----------------------------------------------------------------
1. encode_record returns an EncodedRecord -- never a bare (vector, mask) pair.
2. StateMask uses an EvidenceState enum, never float sentinels.  Active(A,B)
   is determined by the mask alone; no numeric value distinguishes PRESENT
   from UNKNOWN.
3. Known-empty (VERIFIED frozenset()) -> zero sub-vector, mask=PRESENT.
   UNKNOWN -> zero sub-vector, mask=UNKNOWN.
   These are identical numerically but distinguishable via the mask.
4. NOT_APPLICABLE -> zero sub-vector, mask=NOT_APPLICABLE.
   It never enters distance computations because mask != PRESENT.
5. CONFLICTING -> zero sub-vector, mask=CONFLICTING.
   Epistemically distinct from UNKNOWN: disagreement is documented, not absent.
6. If _encode_dimension raises ValueError (unknown term in vocabulary), the
   sub-vector is zeroed and the mask is downgraded to UNKNOWN.  An invalid
   feature must never be silently mistaken for a known-absent feature.
7. encode_pipeline validates edge endpoints against the vocabulary in addition
   to validating nodes.  Silently ignoring unknown edge endpoints would allow
   malformed pipeline graphs to encode as if they had no edges.
8. Distance is defined only over Active(A,B) and returns None when
   Active(A,B) = empty (never 0).
9. All weights must be finite and > 0.  validate_weights enforces this.
10. All terms must be in the vocabulary.  validate_terms enforces this.
11. EncodedRecord.coordinate_schema records the sub-vector length for each
    dimension.  distance() rejects pairs with incompatible schemas before any
    numeric computation.  zip() on vectors of different lengths silently
    truncates -- that must never happen.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple

from .evidence import EvidenceLevel
from .model import DIMENSIONS, ConcurrencyGraph, FeatureRecord, MathRepr, PipelineGraph


# ---------------------------------------------------------------------------
# Vocabulary type
# ---------------------------------------------------------------------------

# OrderedVocabulary: a lexicographically sorted tuple of canonical terms.
# Using a tuple (not a frozenset) guarantees stable positional indexing.
OrderedVocabulary = Tuple[str, ...]

# FeatureVector: a plain list of floats.
FeatureVector = List[float]


def make_vocabulary(terms: Sequence[str]) -> OrderedVocabulary:
    """
    Return a lexicographically ordered tuple of unique terms.

    This is the only valid constructor for OrderedVocabulary.

    >>> make_vocabulary(["functional", "imperative", "object_oriented"])
    ('functional', 'imperative', 'object_oriented')
    """
    return tuple(sorted(set(terms)))


# ---------------------------------------------------------------------------
# State mask
# ---------------------------------------------------------------------------

class EvidenceState(Enum):
    """
    Evidence state for one dimension's sub-vector in the geometric encoding.

    PRESENT        -- the sub-vector carries meaningful data (comparable)
    UNKNOWN        -- insufficient evidence; excluded from Active(A,B)
    NOT_APPLICABLE -- dimension is ill-formed for this implementation;
                      semantically distinct from UNKNOWN
    CONFLICTING    -- sources disagree; excluded from Active(A,B);
                      distinct from UNKNOWN (disagreement is documented,
                      not merely absent)
    """
    PRESENT        = "PRESENT"
    UNKNOWN        = "UNKNOWN"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    CONFLICTING    = "CONFLICTING"


# StateMask: one EvidenceState per canonical dimension, in DIMENSIONS order.
StateMask = Dict[str, EvidenceState]


# ---------------------------------------------------------------------------
# Encoding diagnostic report
# ---------------------------------------------------------------------------

class EncodingWarningKind(str, Enum):
    """
    Classifies the reason a dimension was downgraded to UNKNOWN during encoding.

    UNKNOWN_TERM
        One or more term strings in the feature value were not found in the
        canonical vocabulary for that dimension.  The corpus entry needs
        correction (typo, non-canonical term, or vocabulary extension required).

    MALFORMED_VALUE
        The Python type of the feature value is not supported by the encoder
        for this dimension.  For example, an integer or bare string where a
        frozenset is expected, or a dict where a ConcurrencyGraph is expected.
        This indicates a de-serialisation bug or a corpus authoring error.

    Distinguishing these two kinds is important for research reproducibility:
    - UNKNOWN_TERM → taxonomy issue (fix the corpus or extend the vocabulary)
    - MALFORMED_VALUE → code or schema issue (fix the serialiser or the entry)
    """
    UNKNOWN_TERM    = "unknown_term"
    MALFORMED_VALUE = "malformed_value"


@dataclass
class EncodingWarning:
    """
    A structured record of a failure that occurred during encode_record().

    When _encode_dimension raises ValueError, encode_record downgrades the
    dimension's EvidenceState to UNKNOWN and stores this warning instead of
    silently discarding the error.  The list is attached to the returned
    EncodedRecord as ``encoding_warnings``.

    Attributes
    ----------
    impl_id        : implementation identifier of the record being encoded
    dim_id         : dimension ID where the failure occurred (e.g. "F-PARADIGM")
    original_level : EvidenceLevel declared in the FeatureRecord
    resulting_state: EvidenceState after downgrade (always UNKNOWN)
    kind           : EncodingWarningKind — UNKNOWN_TERM or MALFORMED_VALUE
    error          : the full ValueError message from the failed encoder
    """
    impl_id: str
    dim_id: str
    original_level: EvidenceLevel
    resulting_state: EvidenceState
    kind: "EncodingWarningKind"
    error: str

    def __str__(self) -> str:
        return (
            f"[{self.impl_id}/{self.dim_id}] "
            f"{self.original_level.value} → {self.resulting_state.name} "
            f"({self.kind.value}): {self.error}"
        )


def _evidence_level_to_state(
    level: EvidenceLevel,
    include_inferred: bool = False,
) -> EvidenceState:
    """
    Map an EvidenceLevel to the corresponding EvidenceState.

    CONFLICTING maps to EvidenceState.CONFLICTING (not UNKNOWN) so that
    the distinction is preserved in the geometric representation.
    """
    if level in (EvidenceLevel.VERIFIED, EvidenceLevel.DERIVED, EvidenceLevel.EMPIRICAL):
        return EvidenceState.PRESENT
    if level == EvidenceLevel.INFERRED:
        return EvidenceState.PRESENT if include_inferred else EvidenceState.UNKNOWN
    if level == EvidenceLevel.NOT_APPLICABLE:
        return EvidenceState.NOT_APPLICABLE
    if level == EvidenceLevel.CONFLICTING:
        return EvidenceState.CONFLICTING
    # UNKNOWN
    return EvidenceState.UNKNOWN


# ---------------------------------------------------------------------------
# Input validation helpers
# ---------------------------------------------------------------------------

def validate_weights(weights: Dict[str, float]) -> None:
    """
    Raise ValueError if any weight is non-positive or non-finite.

    Negative weights invert a dimension's contribution; zero weights silently
    suppress it.  NaN or inf weights corrupt aggregate results.  All are caller
    errors.  Use restrict_to= to exclude a dimension rather than weight=0.
    """
    for dim_id, w in weights.items():
        if not math.isfinite(w):
            raise ValueError(
                f"Weight for {dim_id!r} is {w}; weights must be finite positive "
                f"numbers (NaN and inf are not allowed)."
            )
        if w <= 0:
            raise ValueError(
                f"Weight for {dim_id!r} is {w}; weights must be > 0.  "
                f"Use restrict_to= to exclude a dimension rather than "
                f"assigning weight 0 or a negative value."
            )


def validate_terms(
    terms: Sequence[str],
    vocabulary: OrderedVocabulary,
    dim_id: str = "",
) -> None:
    """
    Raise ValueError if any term is not in ``vocabulary``.

    Unknown terms silently produce zero bits indistinguishable from known-absent
    terms without this guard.
    """
    vocab_set = set(vocabulary)
    unknown = [t for t in terms if t not in vocab_set]
    if unknown:
        prefix = f"[{dim_id}] " if dim_id else ""
        raise ValueError(
            f"{prefix}Unknown terms not in vocabulary: {unknown}.  "
            f"Add them to taxonomy.py and regenerate the vocabulary, or "
            f"remove them from the feature value."
        )


# ---------------------------------------------------------------------------
# Per-dimension encoders
# ---------------------------------------------------------------------------

def encode_set(
    terms: Sequence[str],
    vocabulary: OrderedVocabulary,
    dim_id: str = "",
) -> FeatureVector:
    """
    Encode a set-valued feature as a binary indicator vector over ``vocabulary``.

    Parameters
    ----------
    terms : canonical terms present in this feature value
    vocabulary : OrderedVocabulary from make_vocabulary()
    dim_id : optional dimension ID for error messages

    Returns
    -------
    Binary vector of length len(vocabulary): 1.0 if vocabulary[i] in terms else 0.0.

    Raises
    ------
    ValueError if any term is not in vocabulary.
    """
    validate_terms(terms, vocabulary, dim_id)
    term_set = set(terms)
    return [1.0 if t in term_set else 0.0 for t in vocabulary]


def encode_categorical(
    value: str,
    vocabulary: OrderedVocabulary,
    dim_id: str = "",
) -> FeatureVector:
    """
    Encode a categorical feature as a one-hot vector over ``vocabulary``.

    Parameters
    ----------
    value : the single categorical term
    vocabulary : OrderedVocabulary from make_vocabulary()
    dim_id : optional dimension ID for error messages

    Returns
    -------
    One-hot vector of length len(vocabulary).

    Raises
    ------
    ValueError if value is not in vocabulary.
    """
    validate_terms([value], vocabulary, dim_id)
    return [1.0 if t == value else 0.0 for t in vocabulary]


def encode_concurrency(
    graph: ConcurrencyGraph,
    prim_vocab: OrderedVocabulary,
) -> FeatureVector:
    """
    Encode a F-CONCURRENCY ConcurrencyGraph as a flattened node+edge vector.

    Returns the concatenation of:
    - Node membership: binary, length |prim_vocab|
    - Adjacency: binary, length |prim_vocab|^2 (row-major, symmetric: both
      (i,j) and (j,i) are set for each undirected edge {i, j})

    Total length: |prim_vocab| + |prim_vocab|^2.

    Raises
    ------
    ValueError if any node in graph.nodes is not in prim_vocab, or if any
    edge endpoint is not in prim_vocab.
    """
    validate_terms(list(graph.nodes), prim_vocab, "F-CONCURRENCY")
    edge_endpoints = [ep for edge in graph.edges for ep in edge]
    if edge_endpoints:
        validate_terms(edge_endpoints, prim_vocab, "F-CONCURRENCY/edges")

    n = len(prim_vocab)
    idx = {t: i for i, t in enumerate(prim_vocab)}

    # Node membership
    node_vec = [1.0 if t in graph.nodes else 0.0 for t in prim_vocab]

    # Adjacency (symmetric: set both (i,j) and (j,i) for each undirected edge)
    edge_vec = [0.0] * (n * n)
    for edge in graph.edges:
        edge_list = list(edge)
        if len(edge_list) == 2:
            i, j = idx.get(edge_list[0]), idx.get(edge_list[1])
            if i is not None and j is not None:
                edge_vec[i * n + j] = 1.0
                edge_vec[j * n + i] = 1.0

    return node_vec + edge_vec


def encode_pipeline(
    graph: PipelineGraph,
    stage_vocab: OrderedVocabulary,
) -> FeatureVector:
    """
    Encode an F-COMPILATION PipelineGraph as a flattened node+edge vector.

    Returns the concatenation of:
    - Node membership: binary, length |stage_vocab|
    - Adjacency: binary, length |stage_vocab|^2 (row-major)

    Total length: |stage_vocab| + |stage_vocab|^2.

    Raises
    ------
    ValueError if any node in graph.nodes is not in stage_vocab, or if any
    edge endpoint is not in stage_vocab.  The second check catches malformed
    edges that bypass PipelineGraph.__post_init__ validation (e.g. edges
    whose endpoints are declared nodes but not canonical vocabulary terms).
    """
    validate_terms(list(graph.nodes), stage_vocab, "F-COMPILATION")
    # Validate edge endpoints against the vocabulary independently.
    # PipelineGraph.__post_init__ already checks endpoints are in graph.nodes,
    # but graph.nodes might contain terms absent from stage_vocab.
    edge_endpoints = [ep for edge in graph.edges for ep in edge]
    if edge_endpoints:
        validate_terms(edge_endpoints, stage_vocab, "F-COMPILATION/edges")
    n = len(stage_vocab)
    idx = {t: i for i, t in enumerate(stage_vocab)}

    # Node membership
    node_vec = [1.0 if t in graph.nodes else 0.0 for t in stage_vocab]

    # Adjacency (row-major: position i*n+j = edge stage_vocab[i]->stage_vocab[j])
    edge_vec = [0.0] * (n * n)
    for edge in graph.edges:
        if isinstance(edge, (tuple, list)) and len(edge) == 2:
            src, dst = edge
            if src in idx and dst in idx:
                edge_vec[idx[src] * n + idx[dst]] = 1.0

    return node_vec + edge_vec


# ---------------------------------------------------------------------------
# Top-level encoder
# ---------------------------------------------------------------------------

@dataclass
class EncodedRecord:
    """
    The result of encoding a FeatureRecord.

    Attributes
    ----------
    impl_id : implementation identifier
    vector : concatenated feature vector (zeros where mask != PRESENT)
    mask : per-dimension EvidenceState; determines Active(A,B)
    dim_offsets : {dim_id: (start, end)} slices into vector
    vocabularies : {dim_id: OrderedVocabulary} used for this encoding
    coordinate_schema : {dim_id: vector_length} — the length of each
        dimension's sub-vector under its vocabulary.  Two EncodedRecords
        are coordinate-compatible iff their schemas are equal for every
        dimension in the declared Omega.  distance() enforces this before
        any numeric computation.
    """
    impl_id: str
    vector: FeatureVector
    mask: StateMask
    dim_offsets: Dict[str, Tuple[int, int]] = field(default_factory=dict)
    vocabularies: Dict[str, OrderedVocabulary] = field(default_factory=dict)
    coordinate_schema: Dict[str, int] = field(default_factory=dict)
    encoding_warnings: List[EncodingWarning] = field(default_factory=list)

    def sub_vector(self, dim_id: str) -> FeatureVector:
        """Return the sub-vector for one dimension."""
        start, end = self.dim_offsets[dim_id]
        return self.vector[start:end]

    def active_dims(self) -> List[str]:
        """Return dimension IDs where mask == PRESENT."""
        return [d for d, s in self.mask.items() if s == EvidenceState.PRESENT]


def encode_record(
    record: FeatureRecord,
    vocabularies: Optional[Dict[str, OrderedVocabulary]] = None,
    include_inferred: bool = False,
) -> EncodedRecord:
    """
    phi(I) -- encode a full FeatureRecord as an EncodedRecord.

    The returned vector is the concatenation of per-dimension sub-vectors
    in canonical DIMENSIONS order.  Every sub-vector is zero-initialised.
    The mask records the EvidenceState for each dimension.

    Active(A, B) = { d : mask(A)[d] = PRESENT and mask(B)[d] = PRESENT }

    Known-empty (VERIFIED frozenset()) -> zero vector, mask=PRESENT.
    UNKNOWN -> zero vector, mask=UNKNOWN.
    Both produce identical vector bytes; they are distinguishable only via mask.

    If _encode_dimension raises ValueError (unknown term in vocabulary), the
    sub-vector is zeroed and the mask is downgraded to UNKNOWN so that an
    invalid feature is never silently treated as a legitimate known-absent
    feature.  The ValueError message is stored in the mask (not the enum
    value, but the downgrade is recorded in the per-dim state).

    Parameters
    ----------
    record : the FeatureRecord to encode
    vocabularies : optional {dim_id: OrderedVocabulary}; if None, a
        vocabulary is built from the record's own value (single-record vocab)
    include_inferred : if True, INFERRED values are encoded as PRESENT
    """
    from .taxonomy import get_vocabulary_for_dimension  # lazy import

    vector: FeatureVector = []
    mask: StateMask = {}
    dim_offsets: Dict[str, Tuple[int, int]] = {}
    used_vocabs: Dict[str, OrderedVocabulary] = {}
    schema: Dict[str, int] = {}
    warnings: List[EncodingWarning] = []

    for dim_id, dim in DIMENSIONS.items():
        ann = record.get(dim_id)
        state = _evidence_level_to_state(ann.level, include_inferred=include_inferred)

        # Choose vocabulary
        if vocabularies and dim_id in vocabularies:
            vocab = vocabularies[dim_id]
        else:
            vocab = get_vocabulary_for_dimension(dim_id)
        used_vocabs[dim_id] = vocab

        # Record sub-vector length under this vocabulary (schema contract).
        sub_len = (
            len(vocab) + len(vocab) ** 2
            if dim_id in ("F-COMPILATION", "F-CONCURRENCY")
            else len(vocab)
        )
        schema[dim_id] = sub_len

        start = len(vector)

        if state != EvidenceState.PRESENT or ann.value is None:
            # Non-active dimension: zero sub-vector of appropriate length
            sub = _zero_sub_vector(dim_id, vocab)
        else:
            try:
                sub = _encode_dimension(dim_id, dim, ann.value, vocab)
            except ValueError as exc:
                # Downgrade to UNKNOWN so the mask correctly reflects that
                # this dimension carries no valid data.
                # Classify the failure kind so callers can distinguish a
                # vocabulary issue from a type/schema mismatch.
                err_msg = str(exc)
                kind = (
                    EncodingWarningKind.MALFORMED_VALUE
                    if err_msg.startswith("[MALFORMED]")
                    else EncodingWarningKind.UNKNOWN_TERM
                )
                warnings.append(EncodingWarning(
                    impl_id=record.impl_id,
                    dim_id=dim_id,
                    original_level=ann.level,
                    resulting_state=EvidenceState.UNKNOWN,
                    kind=kind,
                    error=err_msg,
                ))
                state = EvidenceState.UNKNOWN
                sub = _zero_sub_vector(dim_id, vocab)

        mask[dim_id] = state
        vector.extend(sub)
        dim_offsets[dim_id] = (start, len(vector))

    return EncodedRecord(
        impl_id=record.impl_id,
        vector=vector,
        mask=mask,
        dim_offsets=dim_offsets,
        vocabularies=used_vocabs,
        coordinate_schema=schema,
        encoding_warnings=warnings,
    )


def _zero_sub_vector(dim_id: str, vocab: OrderedVocabulary) -> FeatureVector:
    """Return a zero sub-vector of the correct length for this dimension."""
    n = len(vocab)
    if dim_id in ("F-COMPILATION", "F-CONCURRENCY"):
        return [0.0] * (n + n * n)
    return [0.0] * n


def _encode_dimension(
    dim_id: str,
    dim,
    value,
    vocab: OrderedVocabulary,
) -> FeatureVector:
    """
    Dispatch to the correct per-dimension encoder.

    Raises
    ------
    ValueError (prefixed "[MALFORMED]")
        If the Python type of ``value`` is not supported for this dimension.
        This indicates a de-serialisation bug or a corpus authoring error,
        not a vocabulary gap.  The caller distinguishes this via the prefix.

    ValueError (no prefix)
        If a term string is not in the canonical vocabulary (from encode_set,
        encode_categorical, or encode_pipeline).

    In both cases the caller (encode_record) catches the ValueError, zeroes
    the sub-vector, downgrades the mask to UNKNOWN, and stores an
    EncodingWarning so the failure is never silent.

    Design rule: every code path must either return a valid FeatureVector or
    raise.  The old silent ``return _zero_sub_vector(...)`` fallback is gone —
    it was indistinguishable from a legitimately empty VERIFIED value.
    """
    if dim.math_repr == MathRepr.CATEGORICAL:
        if not isinstance(value, str):
            raise ValueError(
                f"[MALFORMED] F-EXECUTION (Categorical) expected a str value; "
                f"got {type(value).__name__!r}: {value!r}. "
                f"Each CATEGORICAL dimension stores exactly one string from its vocabulary."
            )
        return encode_categorical(value, vocab, dim_id)

    if dim_id == "F-COMPILATION":
        if isinstance(value, PipelineGraph):
            return encode_pipeline(value, vocab)
        if isinstance(value, dict) and "nodes" in value:
            # Un-hydrated dict from JSON — attempt on-the-fly hydration.
            return encode_pipeline(PipelineGraph.from_dict(value), vocab)
        raise ValueError(
            f"[MALFORMED] F-COMPILATION expected a PipelineGraph; "
            f"got {type(value).__name__!r}: {value!r}. "
            f"Ensure from_dict() hydration ran during corpus load."
        )

    if dim_id == "F-CONCURRENCY":
        if isinstance(value, ConcurrencyGraph):
            return encode_concurrency(value, vocab)
        if isinstance(value, (frozenset, set, list)):
            # Backward compat: flat frozenset (v0.6 corpus format).
            return encode_concurrency(ConcurrencyGraph.from_list(value), vocab)
        if isinstance(value, dict) and "nodes" in value:
            # Un-hydrated dict from JSON — attempt on-the-fly hydration.
            return encode_concurrency(ConcurrencyGraph.from_dict(value), vocab)
        raise ValueError(
            f"[MALFORMED] F-CONCURRENCY expected a ConcurrencyGraph, frozenset, "
            f"set, or list; got {type(value).__name__!r}: {value!r}."
        )

    # Set / Relation / Semantic dimensions: frozenset, set, or list of strings.
    if isinstance(value, (frozenset, set, list)):
        return encode_set(list(value), vocab, dim_id)

    # Any other type (int, float, dict without "nodes", EmpiricalMeasurement, etc.)
    # is a malformed value — raise so the caller emits an EncodingWarning.
    raise ValueError(
        f"[MALFORMED] {dim_id} ({dim.math_repr.value}) expected a frozenset, "
        f"set, or list of strings; got {type(value).__name__!r}: {value!r}. "
        f"This is a de-serialisation bug or corpus authoring error."
    )


# ---------------------------------------------------------------------------
# Distance and projection
# ---------------------------------------------------------------------------

def _jaccard_binary(va: FeatureVector, vb: FeatureVector) -> float:
    """
    Jaccard distance between two binary vectors from encode_set / encode_categorical.

    For binary vectors: Jaccard(A, B) = dot(A,B) / (|A| + |B| - dot(A,B))
    d_Jaccard = 1 - Jaccard

    Edge case: both zero -> Jaccard=1, d=0 (vacuously identical, matches compare.py).

    This matches the _jaccard_sets / _jaccard_graphs operators in compare.py exactly,
    ensuring D_comparison == D_embedding for set-valued and categorical dimensions.
    """
    dot = sum(x * y for x, y in zip(va, vb))
    sum_a = sum(va)
    sum_b = sum(vb)
    union = sum_a + sum_b - dot
    if union == 0.0:
        return 0.0   # Both empty -> identical
    return 1.0 - dot / union


def _angular_distance_vecs(va: FeatureVector, vb: FeatureVector) -> float:
    """
    Normalised angular distance between two real-valued vectors.

    d_angular(x, y) = arccos(cosine(x, y)) / pi  in [0, 1]

    Matches _angular_distance() in compare.py for EMPIRICAL dimensions.
    Zero-vector convention: (0,0)->0.0, (0,nonzero)->0.5.
    """
    mag_a = math.sqrt(sum(x * x for x in va))
    mag_b = math.sqrt(sum(x * x for x in vb))
    if mag_a == 0.0 and mag_b == 0.0:
        return 0.0
    if mag_a == 0.0 or mag_b == 0.0:
        return 0.5
    cosine = sum(x * y for x, y in zip(va, vb)) / (mag_a * mag_b)
    cosine = max(-1.0, min(1.0, cosine))
    return math.acos(cosine) / math.pi


def _dim_distance_from_vectors(
    dim_id: str,
    va: FeatureVector,
    vb: FeatureVector,
) -> float:
    """
    Compute d_i from two sub-vectors using the same operator as compare.py.

    F-COMPILATION (directed graph): node vec + edge vec.
        d_i = 1 - [0.5*Jaccard(nodes) + 0.5*Jaccard(edges)]
    All other structural dims (binary vector): 1 - Jaccard
    EMPIRICAL dimensions are not encoded as binary vectors; they are handled
    separately in compare.py and not reachable here.
    """
    if dim_id == "F-COMPILATION":
        # Split into node and edge portions.
        # node portion length = n, edge portion = n*n, total = n + n*n = n*(n+1)
        # Recover n from vector length L: n = floor((-1 + sqrt(1+4*L)) / 2 + 0.5)
        L = len(va)
        if L > 0:
            n = int((-1 + math.sqrt(1 + 4 * L)) / 2 + 0.5)
            if n * (n + 1) == L:  # sanity check: n + n*n == L
                node_a, edge_a = va[:n], va[n:]
                node_b, edge_b = vb[:n], vb[n:]
                # d_i = 1 - [0.5*Jaccard(nodes) + 0.5*Jaccard(edges)]
                #      = 0.5*(1-Jaccard_nodes) + 0.5*(1-Jaccard_edges)
                #      = 0.5*d_node + 0.5*d_edge
                d_node = _jaccard_binary(node_a, node_b)
                d_edge = _jaccard_binary(edge_a, edge_b)
                return 0.5 * d_node + 0.5 * d_edge
        # Fallback: treat as flat binary
        return _jaccard_binary(va, vb)

    if dim_id == "F-CONCURRENCY":
        # Split into node and edge portions (same layout as F-COMPILATION).
        # node portion length = n, edge portion = n*n, total = n*(n+1).
        #
        # Normalised GED (matches _ged_undirected in compare.py):
        #   GED      = |sym_diff(nodes)| + |sym_diff(edges)|
        #            = popcount(node_a XOR node_b) + popcount(edge_a XOR edge_b)
        #   max_GED  = |N_A| + |N_B| + |E_A| + |E_B|
        #            = popcount(node_a) + popcount(node_b)
        #            + popcount(edge_a) + popcount(edge_b)
        #   d_GRAPH  = GED / max_GED   ∈ [0, 1]
        #
        # Both-empty → d = 0.0 (vacuously identical).
        L = len(va)
        if L > 0:
            n = int((-1 + math.sqrt(1 + 4 * L)) / 2 + 0.5)
            if n * (n + 1) == L:
                node_a, edge_a = va[:n], va[n:]
                node_b, edge_b = vb[:n], vb[n:]
                node_sym_diff = sum(1 for x, y in zip(node_a, node_b) if x != y)
                # Each undirected edge is stored as 2 symmetric bits (i,j) + (j,i).
                # Divide by 2 so edge counts match _ged_undirected in compare.py.
                edge_sym_diff = sum(1 for x, y in zip(edge_a, edge_b) if x != y) // 2
                ged = node_sym_diff + edge_sym_diff
                # max_GED uses edge counts halved for the same reason.
                max_ged = int(sum(node_a) + sum(node_b) + sum(edge_a) // 2 + sum(edge_b) // 2)
                if max_ged == 0:
                    return 0.0  # Both empty — identical (d=0)
                return ged / max_ged
        # Fallback: treat as flat binary
        return _jaccard_binary(va, vb)

    # All other binary-encoded dims: Jaccard distance
    return _jaccard_binary(va, vb)


def distance(
    enc_a: EncodedRecord,
    enc_b: EncodedRecord,
    weights: Optional[Dict[str, float]] = None,
    restrict_to: Optional[List[str]] = None,
) -> Optional[float]:
    """
    Compute D(A, B; Omega) -- the architectural distance between two encoded records.

    Uses the same per-dimension operators as compare.py so that
    D_embedding == D_comparison:
      - Set/graph dimensions: 1 - Jaccard (on binary vectors)
      - F-COMPILATION: 1 - [0.5*Jac_nodes + 0.5*Jac_edges]
      - Categorical: 1 - Jaccard (binary one-hot vectors)

    Returns None when Active(A, B) ∩ Omega = empty (never 0).

    Parameters
    ----------
    enc_a, enc_b : EncodedRecords from encode_record()
    weights : optional {dim_id: float}; must all be finite and > 0
    restrict_to : optional list of dimension IDs (Omega); None = all 8 dims

    Raises
    ------
    ValueError
        If any weight is non-finite or <= 0.
        If enc_a and enc_b have incompatible coordinate schemas for any
        dimension in Omega (i.e. built from different vocabularies).
    """
    if weights is not None:
        validate_weights(weights)

    omega = restrict_to if restrict_to is not None else list(DIMENSIONS.keys())

    # Schema compatibility check: reject mismatched vocabularies before any
    # numeric work.  zip() on vectors of different lengths silently truncates;
    # this guard makes the mismatch explicit.
    if enc_a.coordinate_schema and enc_b.coordinate_schema:
        incompatible = [
            d for d in omega
            if d in enc_a.coordinate_schema
            and d in enc_b.coordinate_schema
            and enc_a.coordinate_schema[d] != enc_b.coordinate_schema[d]
        ]
        if incompatible:
            details = "; ".join(
                f"{d}: len_a={enc_a.coordinate_schema[d]} len_b={enc_b.coordinate_schema[d]}"
                for d in incompatible
            )
            raise ValueError(
                f"Incompatible coordinate schemas for {enc_a.impl_id!r} vs "
                f"{enc_b.impl_id!r}.  Dimensions {incompatible} have different "
                f"sub-vector lengths, meaning they were encoded under different "
                f"vocabularies.  Re-encode both records with the same shared "
                f"vocabulary.  Details: {details}"
            )

    # Active(A, B) ∩ Omega
    active = [
        d for d in omega
        if enc_a.mask.get(d) == EvidenceState.PRESENT
        and enc_b.mask.get(d) == EvidenceState.PRESENT
        and d in enc_a.dim_offsets
        and d in enc_b.dim_offsets
    ]

    if not active:
        return None

    def _w(d: str) -> float:
        return weights[d] if weights and d in weights else 1.0

    total_w = sum(_w(d) for d in active)
    if total_w == 0.0:
        return None

    weighted_dist = 0.0
    for d in active:
        va = enc_a.sub_vector(d)
        vb = enc_b.sub_vector(d)
        if not va:
            continue
        if len(va) != len(vb):
            # Should be caught by schema check above; guard here as a safety net.
            raise ValueError(
                f"Sub-vector length mismatch for dimension {d!r}: "
                f"{enc_a.impl_id!r} has {len(va)}, {enc_b.impl_id!r} has {len(vb)}."
            )
        d_i = _dim_distance_from_vectors(d, va, vb)
        weighted_dist += _w(d) * d_i

    return weighted_dist / total_w


def coverage(
    enc_a: EncodedRecord,
    enc_b: EncodedRecord,
    weights: Optional[Dict[str, float]] = None,
    restrict_to: Optional[List[str]] = None,
) -> float:
    """
    Compute C(A, B; Omega) -- evidence coverage.

    C = active_weight / total_omega_weight.

    Returns 0.0 when Omega is empty.
    """
    omega = restrict_to if restrict_to is not None else list(DIMENSIONS.keys())
    if not omega:
        return 0.0

    def _w(d: str) -> float:
        return weights[d] if weights and d in weights else 1.0

    total_w = sum(_w(d) for d in omega)
    if total_w == 0.0:
        return 0.0

    active_w = sum(
        _w(d) for d in omega
        if enc_a.mask.get(d) == EvidenceState.PRESENT
        and enc_b.mask.get(d) == EvidenceState.PRESENT
    )
    return active_w / total_w


def project(
    enc: EncodedRecord,
    keep_dimension_ids: List[str],
) -> EncodedRecord:
    """
    Return a new EncodedRecord restricted to ``keep_dimension_ids``.

    The returned record's vector is the concatenation of sub-vectors for the
    kept dimensions only.  Dimensions not in keep_dimension_ids are dropped.

    coordinate_schema and encoding_warnings are preserved for the retained
    dimensions.  Dropping them on projection would lose schema-compatibility
    information needed by distance() and diagnostic traceability needed by
    research consumers.
    """
    new_vector: FeatureVector = []
    new_offsets: Dict[str, Tuple[int, int]] = {}
    new_mask: StateMask = {}
    new_vocabs: Dict[str, OrderedVocabulary] = {}
    new_schema: Dict[str, int] = {}

    for dim_id in keep_dimension_ids:
        if dim_id not in enc.dim_offsets:
            continue
        sub = enc.sub_vector(dim_id)
        start = len(new_vector)
        new_vector.extend(sub)
        new_offsets[dim_id] = (start, len(new_vector))
        new_mask[dim_id] = enc.mask.get(dim_id, EvidenceState.UNKNOWN)
        if dim_id in enc.vocabularies:
            new_vocabs[dim_id] = enc.vocabularies[dim_id]
        if dim_id in enc.coordinate_schema:
            new_schema[dim_id] = enc.coordinate_schema[dim_id]

    # Preserve only warnings that belong to retained dimensions so that
    # diagnostic output remains accurate for the projected subset.
    retained_warnings = [
        w for w in enc.encoding_warnings
        if w.dim_id in keep_dimension_ids
    ]

    return EncodedRecord(
        impl_id=enc.impl_id,
        vector=new_vector,
        mask=new_mask,
        dim_offsets=new_offsets,
        vocabularies=new_vocabs,
        coordinate_schema=new_schema,
        encoding_warnings=retained_warnings,
    )
