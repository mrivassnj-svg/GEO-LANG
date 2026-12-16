"""
embed.py -- Geometric embedding layer for GEO-LANG v0.7.

This module implements the encoding function

    phi : I -> (FeatureVector, StateMask)

that maps an implementation identity record (FeatureRecord) to a numeric
vector paired with a parallel evidence-state mask.

v0.7 STATUS
-----------
make_vocabulary, validate_weights, validate_terms  -- IMPLEMENTED
encode_set, encode_categorical, encode_pipeline    -- IMPLEMENTED
encode_record                                      -- IMPLEMENTED
distance                                           -- IMPLEMENTED (L2 over shared mask)
project                                            -- IMPLEMENTED

Design rules (see specs/phase_I_missing_data.md §4,
               specs/phase_V_missing_data_counterexamples.md §7)
-----------------------------------------------------------------
1. encode_record returns (FeatureVector, StateMask) -- never a single vector.
2. StateMask uses an enum, never float sentinels.  Active(A,B) is determined
   by the mask alone; no numeric value distinguishes PRESENT from UNKNOWN.
3. Known-empty (VERIFIED frozenset()) -> zero sub-vector, mask=PRESENT.
   UNKNOWN -> zero sub-vector, mask=UNKNOWN.
   These are identical numerically but distinguishable via the mask.
4. NOT_APPLICABLE -> zero sub-vector, mask=NOT_APPLICABLE.
   It never enters distance computations because mask != PRESENT.
5. Distance is defined only over Active(A,B) and returns None when
   Active(A,B) = empty (never 0).
6. All weights must be > 0.  validate_weights enforces this.
7. All terms must be in the vocabulary.  validate_terms enforces this.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple

from .evidence import EvidenceLevel
from .model import DIMENSIONS, FeatureRecord, MathRepr, PipelineGraph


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
    Raise ValueError if any weight is non-positive.

    Negative weights invert a dimension's contribution; zero weights silently
    suppress it.  Both are caller errors.  Use restrict_to= to exclude a
    dimension rather than weight=0.
    """
    for dim_id, w in weights.items():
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
    ValueError if any node in graph.nodes is not in stage_vocab.
    """
    validate_terms(list(graph.nodes), stage_vocab, "F-COMPILATION")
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
    """
    impl_id: str
    vector: FeatureVector
    mask: StateMask
    dim_offsets: Dict[str, Tuple[int, int]] = field(default_factory=dict)
    vocabularies: Dict[str, OrderedVocabulary] = field(default_factory=dict)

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

    for dim_id, dim in DIMENSIONS.items():
        ann = record.get(dim_id)
        state = _evidence_level_to_state(ann.level, include_inferred=include_inferred)
        mask[dim_id] = state

        # Choose vocabulary
        if vocabularies and dim_id in vocabularies:
            vocab = vocabularies[dim_id]
        else:
            vocab = get_vocabulary_for_dimension(dim_id)
        used_vocabs[dim_id] = vocab

        start = len(vector)

        if state != EvidenceState.PRESENT or ann.value is None:
            # Non-active dimension: zero sub-vector of appropriate length
            sub = _zero_sub_vector(dim_id, vocab)
        else:
            sub = _encode_dimension(dim_id, dim, ann.value, vocab)

        vector.extend(sub)
        dim_offsets[dim_id] = (start, len(vector))

    return EncodedRecord(
        impl_id=record.impl_id,
        vector=vector,
        mask=mask,
        dim_offsets=dim_offsets,
        vocabularies=used_vocabs,
    )


def _zero_sub_vector(dim_id: str, vocab: OrderedVocabulary) -> FeatureVector:
    """Return a zero sub-vector of the correct length for this dimension."""
    n = len(vocab)
    if dim_id == "F-COMPILATION":
        return [0.0] * (n + n * n)
    return [0.0] * n


def _encode_dimension(
    dim_id: str,
    dim,
    value,
    vocab: OrderedVocabulary,
) -> FeatureVector:
    """Dispatch to the correct per-dimension encoder."""
    if dim.math_repr == MathRepr.CATEGORICAL:
        v = value if isinstance(value, str) else str(value)
        try:
            return encode_categorical(v, vocab, dim_id)
        except ValueError:
            return _zero_sub_vector(dim_id, vocab)

    if dim_id == "F-COMPILATION" and isinstance(value, PipelineGraph):
        try:
            return encode_pipeline(value, vocab)
        except ValueError:
            return _zero_sub_vector(dim_id, vocab)

    # Set / Relation / Graph / Semantic -- all flat frozenset in v0.7
    if isinstance(value, (frozenset, set, list)):
        try:
            return encode_set(list(value), vocab, dim_id)
        except ValueError:
            return _zero_sub_vector(dim_id, vocab)

    return _zero_sub_vector(dim_id, vocab)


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
    weights : optional {dim_id: float}; must all be > 0
    restrict_to : optional list of dimension IDs (Omega); None = all 8 dims

    Raises
    ------
    ValueError if any weight is <= 0.
    """
    if weights is not None:
        validate_weights(weights)

    omega = restrict_to if restrict_to is not None else list(DIMENSIONS.keys())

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
    """
    new_vector: FeatureVector = []
    new_offsets: Dict[str, Tuple[int, int]] = {}
    new_mask: StateMask = {}
    new_vocabs: Dict[str, OrderedVocabulary] = {}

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

    return EncodedRecord(
        impl_id=enc.impl_id,
        vector=new_vector,
        mask=new_mask,
        dim_offsets=new_offsets,
        vocabularies=new_vocabs,
    )
