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
- encode_set(terms, vocabulary)   -> binary or TF-IDF vector over vocabulary
- encode_categorical(value, vocab) -> one-hot vector
- encode_pipeline(graph)           -> adjacency-based vector
- encode_record(record)            -> concatenated vector for all 8 dimensions
- distance(vec_a, vec_b)           -> proven pseudo-metric (initially L2 / cosine)
- project(vec, dimension_ids)      -> sub-vector projection
"""

from __future__ import annotations

from typing import Dict, FrozenSet, List, Optional, Sequence

from .model import DIMENSIONS, FeatureRecord, MathRepr, PipelineGraph


# ---------------------------------------------------------------------------
# Type aliases (descriptive, not enforced at runtime in this stub)
# ---------------------------------------------------------------------------

# A feature vector is a plain list of floats.  The coordinate space is defined
# by the vocabulary ordering fixed at encoding time.
FeatureVector = List[float]

# A vocabulary is an ordered frozenset of canonical terms for one dimension.
Vocabulary = FrozenSet[str]


# ---------------------------------------------------------------------------
# Phase IV interface (stubs)
# ---------------------------------------------------------------------------

def encode_set(
    terms: Sequence[str],
    vocabulary: Vocabulary,
) -> FeatureVector:
    """
    Encode a set-valued feature as a binary indicator vector over ``vocabulary``.

    Parameters
    ----------
    terms:
        The set of canonical terms present in this feature value.
    vocabulary:
        The ordered vocabulary (frozenset) for this dimension.
        Term ordering is fixed lexicographically for reproducibility.

    Returns
    -------
    A binary vector v where v[i] = 1.0 if vocabulary[i] in terms, else 0.0.

    Status
    ------
    NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "encode_set is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )


def encode_categorical(value: str, vocabulary: Vocabulary) -> FeatureVector:
    """
    Encode a categorical feature as a one-hot vector over ``vocabulary``.

    Status: NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "encode_categorical is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )


def encode_pipeline(graph: PipelineGraph, stage_vocab: Vocabulary) -> FeatureVector:
    """
    Encode an F-COMPILATION PipelineGraph as a flattened adjacency vector.

    The vector represents both node membership (binary, len = |stage_vocab|)
    and edge presence (binary, len = |stage_vocab|^2) concatenated.

    Status: NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "encode_pipeline is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )


def encode_record(record: FeatureRecord) -> FeatureVector:
    """
    phi(I) -- encode a full FeatureRecord as a single concatenated vector.

    This is the top-level encoding function that realises the mapping

        phi : I -> G

    where G is the product feature space defined by the 8 GEO-LANG dimensions.

    The returned vector is the concatenation of per-dimension encodings in
    canonical DIMENSIONS order.  Dimensions with UNKNOWN or NOT_APPLICABLE
    evidence contribute a zero sub-vector of the appropriate length.

    Status: NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "encode_record (phi) is not yet implemented.  "
        "This is the primary Phase IV deliverable (phases/IV/README.md)."
    )


def distance(vec_a: FeatureVector, vec_b: FeatureVector) -> float:
    """
    Compute the distance d(phi(A), phi(B)) in the encoded feature space.

    The distance function must satisfy the pseudo-metric axioms:
      1. d(x, x) = 0
      2. d(x, y) = d(y, x)          (symmetry)
      3. d(x, z) <= d(x, y) + d(y, z)  (triangle inequality)

    Proof of these properties for the chosen metric is a Phase V deliverable.

    Status: NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "distance is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md).  "
        "Proof of pseudo-metric properties is a Phase V deliverable."
    )


def project(
    vec: FeatureVector,
    keep_dimension_ids: List[str],
    all_dimension_ids: Optional[List[str]] = None,
) -> FeatureVector:
    """
    Return the sub-vector corresponding to ``keep_dimension_ids``.

    This realises the projection map pi_S : G -> G_S.

    Status: NOT IMPLEMENTED -- Phase IV (v0.7).
    """
    raise NotImplementedError(
        "project is not yet implemented.  "
        "Tracked in Phase IV (phases/IV/README.md)."
    )
