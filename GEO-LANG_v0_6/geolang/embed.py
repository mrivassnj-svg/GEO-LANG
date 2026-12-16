"""
embed.py -- Geometric embedding layer for GEO-LANG v0.7 (Phase IV stub).

This module defines the interface and planned implementation for the formal
encoding function

    phi : I -> G

that maps an implementation identity record (FeatureRecord) to a point in a
mathematical feature space G.

v0.6 STATUS: This module is a *typed stub*.  The interface is defined and
documented so that:
  1. The gap between the declared ontology and actual geometric implementation
     is explicit and tracked in code, not only in documentation.
  2. Phase IV development has a clear target signature to implement against.
  3. Tests can be written against the interface before the body is complete.

None of the encode_* functions perform real computations yet.  They all raise
NotImplementedError with a message pointing to the Phase IV tracking issue.

Planned for v0.7
-----------------
- encode_set(terms, vocabulary)    -> binary indicator vector over OrderedVocabulary
- encode_categorical(value, vocab) -> one-hot vector over OrderedVocabulary
- encode_pipeline(graph)           -> node-membership + adjacency vector
- encode_record(record)            -> concatenated vector for all 8 dimensions
- distance(vec_a, vec_b)           -> proven pseudo-metric (initially L2 / cosine)
- project(vec, dimension_ids)      -> sub-vector projection

Design notes (v0.7 targets)
-----------------------------
Vocabulary ordering
    A frozenset does not guarantee element ordering, so reproducible vector
    coordinates cannot be derived from one directly.  This module uses
    OrderedVocabulary (a Tuple[str, ...] fixed in lexicographic order) as the
    canonical type for all vocabularies.  The helper ``make_vocabulary``
    produces one from any iterable of strings.

    Rule: the same OrderedVocabulary must be used for encoding and for any
    downstream distance or projection computation.  Mixing vocabularies produces
    silently wrong vectors.

Unknown vs absent features
    A feature that is UNKNOWN (insufficient evidence) must NOT produce the same
    encoding as a feature that is known to be the empty set.  The encode_record
    function will use a distinct NaN sentinel sub-vector for UNKNOWN dimensions
    so that distance computations can exclude them rather than treating them as
    zero.  The validate_weights helper enforces that callers do not accidentally
    zero-out UNKNOWN dimensions by assigning weight 0 to known dimensions.

Negative weights
    Negative dimension weights are mathematically meaningless in an aggregation
    context (they would invert the contribution of a dimension) and are almost
    certainly a caller error.  validate_weights raises ValueError for any
    weight <= 0.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

from .model import DIMENSIONS, FeatureRecord, PipelineGraph


# ---------------------------------------------------------------------------
# Vocabulary type
# ---------------------------------------------------------------------------

# OrderedVocabulary is a lexicographically sorted tuple of canonical terms.
# Using a tuple (not a frozenset) guarantees stable positional indexing, which
# is required for reproducible vector coordinates.
OrderedVocabulary = Tuple[str, ...]

# FeatureVector: a plain list of floats.  NaN entries signal UNKNOWN evidence
# for a sub-vector; callers must handle them explicitly.
FeatureVector = List[float]


def make_vocabulary(terms: Sequence[str]) -> OrderedVocabulary:
    """
    Return a lexicographically ordered tuple of unique terms.

    This is the only valid way to create an OrderedVocabulary — it fixes the
    term ordering that all encode_* functions depend on for reproducibility.

    Parameters
    ----------
    terms:
        Any iterable of canonical term strings (duplicates are removed).

    Returns
    -------
    A sorted tuple of unique strings.

    Example
    -------
    >>> make_vocabulary(["functional", "imperative", "object_oriented"])
    ('functional', 'imperative', 'object_oriented')
    """
    return tuple(sorted(set(terms)))


# ---------------------------------------------------------------------------
# Input validation helpers
# ---------------------------------------------------------------------------

def validate_weights(weights: Dict[str, float]) -> None:
    """
    Raise ValueError if any weight is non-positive.

    Parameters
    ----------
    weights:
        Mapping from dimension ID to float weight.

    Raises
    ------
    ValueError
        If any weight is <= 0.  Negative weights invert a dimension's
        contribution; zero weights silently suppress it.  Both are almost
        certainly caller errors rather than intentional choices.

    Example
    -------
    >>> validate_weights({"F-PARADIGM": 2.0, "F-EXECUTION": 1.0})  # ok
    >>> validate_weights({"F-PARADIGM": -1.0})
    ValueError: Weight for 'F-PARADIGM' is -1.0; weights must be > 0.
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

    Unknown terms that silently pass through the encoder would produce zero
    bits in the output vector — indistinguishable from known absent terms.
    This guard makes the error explicit.

    Parameters
    ----------
    terms:
        The candidate terms to validate.
    vocabulary:
        The OrderedVocabulary for this dimension.
    dim_id:
        Optional dimension ID for clearer error messages.

    Raises
    ------
    ValueError
        If any term in ``terms`` is absent from ``vocabulary``.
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
# Phase IV interface (stubs)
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
    terms:
        The canonical terms present in this feature value.  Every term must
        appear in ``vocabulary``; unknown terms raise ValueError (they would
        otherwise silently produce a zero bit, indistinguishable from a
        known-absent term).
    vocabulary:
        An OrderedVocabulary produced by ``make_vocabulary``.  The fixed
        lexicographic order determines coordinate positions.
    dim_id:
        Optional dimension ID for clearer error messages.

    Returns
    -------
    A binary vector v of length len(vocabulary) where:
        v[i] = 1.0  if vocabulary[i] in terms
        v[i] = 0.0  otherwise

    Raises
    ------
    ValueError
        If any term in ``terms`` is not in ``vocabulary``.

    Status
    ------
    NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    validate_terms(terms, vocabulary, dim_id)
    raise NotImplementedError(
        "encode_set is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )


def encode_categorical(
    value: str,
    vocabulary: OrderedVocabulary,
    dim_id: str = "",
) -> FeatureVector:
    """
    Encode a categorical feature as a one-hot vector over ``vocabulary``.

    Parameters
    ----------
    value:
        The single categorical value.  Must appear in ``vocabulary``.
    vocabulary:
        An OrderedVocabulary produced by ``make_vocabulary``.
    dim_id:
        Optional dimension ID for clearer error messages.

    Returns
    -------
    A one-hot vector of length len(vocabulary) with a 1.0 at the index of
    ``value`` and 0.0 elsewhere.

    Raises
    ------
    ValueError
        If ``value`` is not in ``vocabulary``.

    Status
    ------
    NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    validate_terms([value], vocabulary, dim_id)
    raise NotImplementedError(
        "encode_categorical is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )


def encode_pipeline(
    graph: PipelineGraph,
    stage_vocab: OrderedVocabulary,
) -> FeatureVector:
    """
    Encode an F-COMPILATION PipelineGraph as a flattened node+edge vector.

    The returned vector is the concatenation of:
      - A node-membership sub-vector of length |stage_vocab|: 1.0 if the stage
        is present in graph.nodes, 0.0 otherwise.
      - An adjacency sub-vector of length |stage_vocab|^2: 1.0 if the directed
        edge (stage_vocab[i], stage_vocab[j]) is present in graph.edges, 0.0
        otherwise.  Indexed row-major: position i * |stage_vocab| + j.

    Total length: |stage_vocab| + |stage_vocab|^2.

    Parameters
    ----------
    graph:
        A PipelineGraph whose nodes and edges are drawn from ``stage_vocab``.
    stage_vocab:
        An OrderedVocabulary of canonical stage names (from taxonomy.py).

    Raises
    ------
    ValueError
        If any node in ``graph.nodes`` is not in ``stage_vocab``.

    Status
    ------
    NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    validate_terms(list(graph.nodes), stage_vocab, "F-COMPILATION")
    raise NotImplementedError(
        "encode_pipeline is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )


def encode_record(
    record: FeatureRecord,
    vocabularies: Optional[Dict[str, OrderedVocabulary]] = None,
) -> FeatureVector:
    """
    phi(I) -- encode a full FeatureRecord as a single concatenated vector.

    This is the top-level encoding function that realises the mapping

        phi : I -> G

    where G is the product feature space defined by the 8 GEO-LANG dimensions.

    The returned vector is the concatenation of per-dimension encodings in
    canonical DIMENSIONS order.  Dimensions with UNKNOWN or NOT_APPLICABLE
    evidence contribute a NaN sub-vector of the appropriate length -- NOT a
    zero sub-vector.  This distinction is critical:

        zero sub-vector  =>  the feature is known to be empty
        NaN sub-vector   =>  evidence is insufficient; exclude from distance

    Callers computing distance must mask NaN positions rather than treating
    them as zero.

    Parameters
    ----------
    record:
        The FeatureRecord to encode.
    vocabularies:
        Optional mapping from dimension ID to OrderedVocabulary.  When None,
        default vocabularies derived from taxonomy.py are used (planned for
        v0.7 implementation).

    Status
    ------
    NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "encode_record (phi) is not yet implemented.  "
        "This is the primary Phase IV deliverable (phases/IV/README.md).  "
        "IMPORTANT: UNKNOWN dimensions must produce NaN sub-vectors, not "
        "zero sub-vectors, to remain distinguishable from known-empty features."
    )


def distance(
    vec_a: FeatureVector,
    vec_b: FeatureVector,
    weights: Optional[Dict[int, float]] = None,
) -> float:
    """
    Compute the distance d(phi(A), phi(B)) in the encoded feature space.

    NaN positions (UNKNOWN dimensions) are excluded from the computation;
    the distance is computed over the sub-space of mutually known dimensions.
    When no dimensions are mutually known the result is None, not 0.

    The distance function must satisfy the pseudo-metric axioms over the
    sub-space of non-NaN positions:
      1. d(x, x) = 0
      2. d(x, y) = d(y, x)                       (symmetry)
      3. d(x, z) <= d(x, y) + d(y, z)             (triangle inequality)

    Note: (3) holds for L2 and cosine distance but requires proof for the
    mixed-dimension hybrid space.  This is a Phase V deliverable.

    Parameters
    ----------
    weights:
        Optional per-position weights.  Must all be > 0 if provided.
        Use ``validate_weights`` before calling.

    Status
    ------
    NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    if weights is not None:
        validate_weights({str(k): v for k, v in weights.items()})
    raise NotImplementedError(
        "distance is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md).  "
        "Proof of pseudo-metric properties over NaN-masked sub-space is a "
        "Phase V deliverable."
    )


def project(
    vec: FeatureVector,
    keep_dimension_ids: List[str],
    all_dimension_ids: Optional[List[str]] = None,
) -> FeatureVector:
    """
    Return the sub-vector corresponding to ``keep_dimension_ids``.

    This realises the projection map pi_S : G -> G_S.

    Parameters
    ----------
    vec:
        A full FeatureVector produced by ``encode_record``.
    keep_dimension_ids:
        The dimension IDs whose sub-vectors to retain.
    all_dimension_ids:
        The ordered list of all dimension IDs used when ``vec`` was produced.
        Defaults to the canonical DIMENSIONS order if None.

    Status
    ------
    NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "project is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )
