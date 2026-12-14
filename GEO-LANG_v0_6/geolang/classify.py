"""
classify.py — Classification utilities for GEO-LANG v0.6.

Provides:
  - DimensionProfile: a per-dimension summary of a FeatureRecord
  - classify_record: produce a full DimensionProfile set for one record
  - ClassificationSummary: tabular/text summary helpers
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .evidence import Annotated, EvidenceLevel
from .model import DIMENSIONS, FeatureDimension, FeatureRecord


# ---------------------------------------------------------------------------
# Dimension profile
# ---------------------------------------------------------------------------

@dataclass
class DimensionProfile:
    """
    The resolved classification result for a single (record, dimension) pair.
    """

    dimension: FeatureDimension
    annotated: Annotated

    @property
    def dimension_id(self) -> str:
        return self.dimension.id

    @property
    def level(self) -> EvidenceLevel:
        return self.annotated.level

    @property
    def value(self):
        return self.annotated.value

    @property
    def is_known(self) -> bool:
        """
        True if the dimension has been investigated and documented.

        CONFLICTING is "known" — it records a documented disagreement.
        Only UNKNOWN and NOT_APPLICABLE represent genuine knowledge gaps.
        """
        return self.annotated.level not in (
            EvidenceLevel.UNKNOWN,
            EvidenceLevel.NOT_APPLICABLE,
        )

    @property
    def is_comparable(self) -> bool:
        return self.annotated.is_comparable()

    def __str__(self) -> str:
        val = self.value if self.value is not None else "—"
        return (
            f"{self.dimension_id:<18} "
            f"[{self.level.value:<15}]  "
            f"{str(val)}"
        )


# ---------------------------------------------------------------------------
# Record classification
# ---------------------------------------------------------------------------

def classify_record(record: FeatureRecord) -> Dict[str, DimensionProfile]:
    """
    Return a mapping of dimension_id → DimensionProfile for every dimension.

    Dimensions absent from the record are assigned UNKNOWN / None.
    """
    profiles: Dict[str, DimensionProfile] = {}
    for dim_id, dim in DIMENSIONS.items():
        ann = record.features.get(
            dim_id,
            Annotated(value=None, level=EvidenceLevel.UNKNOWN),
        )
        profiles[dim_id] = DimensionProfile(dimension=dim, annotated=ann)
    return profiles


# ---------------------------------------------------------------------------
# Classification summary
# ---------------------------------------------------------------------------

@dataclass
class ClassificationSummary:
    """Human-readable and machine-queryable summary for one FeatureRecord."""

    impl_id: str
    name: str
    profiles: Dict[str, DimensionProfile]

    @classmethod
    def from_record(cls, record: FeatureRecord) -> "ClassificationSummary":
        return cls(
            impl_id=record.impl_id,
            name=record.name,
            profiles=classify_record(record),
        )

    def known_dimensions(self) -> List[DimensionProfile]:
        return [p for p in self.profiles.values() if p.is_known]

    def unknown_dimensions(self) -> List[DimensionProfile]:
        return [p for p in self.profiles.values() if not p.is_known]

    def comparable_dimensions(self) -> List[DimensionProfile]:
        return [p for p in self.profiles.values() if p.is_comparable]

    def coverage_fraction(self) -> float:
        return len(self.known_dimensions()) / len(DIMENSIONS)

    def print_table(self) -> None:
        header = f"=== {self.name} ({self.impl_id}) ==="
        print(header)
        print("-" * len(header))
        for dim_id in DIMENSIONS:
            print(f"  {self.profiles[dim_id]}")
        known = len(self.known_dimensions())
        total = len(DIMENSIONS)
        print(f"  Coverage: {known}/{total} = {self.coverage_fraction():.0%}")
        print()


def summarise_corpus(records) -> List[ClassificationSummary]:
    """Return a ClassificationSummary for each record in an iterable."""
    return [ClassificationSummary.from_record(r) for r in records]
