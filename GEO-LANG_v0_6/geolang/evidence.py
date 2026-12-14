"""
evidence.py — Evidence levels and annotated value container.

Every value stored in the corpus is wrapped in an Annotated object that
carries both the raw value and a mandatory EvidenceLevel tag.  The level
governs whether the value participates in default comparisons.

CONFLICTING entries carry an explicit ``conflicting_values`` list — the two
(or more) contradictory claims — so the disagreement is documented rather than
silently suppressed.  They are still excluded from comparisons.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, List, Optional


# ---------------------------------------------------------------------------
# Evidence levels
# ---------------------------------------------------------------------------

class EvidenceLevel(str, Enum):
    """
    Seven-level evidence hierarchy for GEO-LANG v0.6.

    Only VERIFIED, DERIVED, and EMPIRICAL values are included in default
    similarity comparisons.  INFERRED is excluded by default.  The remaining
    levels are non-comparable sentinels.
    """

    VERIFIED    = "VERIFIED"       # Supported by an authoritative source
    DERIVED     = "DERIVED"        # Obtained through a documented derivation
    EMPIRICAL   = "EMPIRICAL"      # Supported by experimental measurements
    INFERRED    = "INFERRED"       # Provisional interpretation — excluded by default
    UNKNOWN     = "UNKNOWN"        # Insufficient evidence (never means zero)
    NOT_APPLICABLE = "NOT_APPLICABLE"  # Feature does not apply to this implementation
    CONFLICTING = "CONFLICTING"    # Sources or observations disagree

    # Convenience predicates ------------------------------------------------

    def is_comparable(self, include_inferred: bool = False) -> bool:
        """Return True if this level may participate in a comparison."""
        if self in _NON_COMPARABLE:
            return False
        if self is EvidenceLevel.INFERRED:
            return include_inferred
        return True

    def is_absent(self) -> bool:
        """Return True if the value represents a missing / inapplicable datum."""
        return self in _NON_COMPARABLE


# Levels that carry no comparable value at all.
_NON_COMPARABLE: frozenset[EvidenceLevel] = frozenset({
    EvidenceLevel.UNKNOWN,
    EvidenceLevel.NOT_APPLICABLE,
    EvidenceLevel.CONFLICTING,
})


# ---------------------------------------------------------------------------
# Annotated value container
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Annotated:
    """
    A value paired with its evidence level and an optional free-text note.

    Parameters
    ----------
    value:
        The raw feature value.  May be a scalar, frozenset, tuple, or any
        hashable structure.  ``None`` is acceptable when ``level`` is a
        sentinel (UNKNOWN, NOT_APPLICABLE, CONFLICTING).
    level:
        The evidence level that qualifies this value.
    note:
        Optional free-text provenance or derivation note.
    source:
        Optional citation or URL backing VERIFIED / EMPIRICAL claims.
    conflicting_values:
        Only used when ``level`` is CONFLICTING.  A list of the contradictory
        claims (each a dict with at least a ``"value"`` key and optionally
        ``"source"`` and ``"note"`` keys).  Preserves the disagreement on
        record rather than discarding it.
    """

    value: Any
    level: EvidenceLevel
    note: Optional[str] = field(default=None)
    source: Optional[str] = field(default=None)
    conflicting_values: Optional[List[dict]] = field(default=None)

    def __post_init__(self) -> None:
        if not isinstance(self.level, EvidenceLevel):
            object.__setattr__(self, "level", EvidenceLevel(self.level))
        # conflicting_values is only meaningful on CONFLICTING entries.
        if self.conflicting_values is not None and self.level is not EvidenceLevel.CONFLICTING:
            raise ValueError(
                f"conflicting_values may only be set when level=CONFLICTING "
                f"(got level={self.level.value})"
            )

    # Comparison helpers ----------------------------------------------------

    def is_comparable(self, include_inferred: bool = False) -> bool:
        """Delegate to EvidenceLevel."""
        return self.level.is_comparable(include_inferred=include_inferred)

    # Serialisation helpers -------------------------------------------------

    def to_dict(self) -> dict:
        d: dict = {"level": self.level.value}
        if self.value is not None:
            # Delegate to PipelineGraph's own serialiser if present.
            # Import lazily to avoid circular imports (model imports evidence).
            v = self.value
            if hasattr(v, "to_dict") and callable(v.to_dict):
                v = v.to_dict()
            elif isinstance(v, frozenset):
                v = sorted(v)
            elif isinstance(v, set):
                v = sorted(v)
            d["value"] = v
        if self.note:
            d["note"] = self.note
        if self.source:
            d["source"] = self.source
        if self.conflicting_values:
            d["conflicting_values"] = self.conflicting_values
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Annotated":
        level = EvidenceLevel(d["level"])
        raw = d.get("value")
        # Re-hydrate lists that represent sets as frozensets where appropriate.
        # Caller (FeatureRecord) is responsible for deeper type coercion.
        return cls(
            value=raw,
            level=level,
            note=d.get("note"),
            source=d.get("source"),
            conflicting_values=d.get("conflicting_values"),
        )

    def __repr__(self) -> str:
        return f"Annotated({self.value!r}, {self.level.value})"
