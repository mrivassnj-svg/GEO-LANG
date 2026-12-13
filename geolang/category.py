"""Minimal typed mapping and composition utilities.

These utilities validate declared feature-key preservation. They do not claim that
arbitrary GEO-LANG ontology relations form a category.
"""
from dataclasses import dataclass
from typing import Callable, Any
from .model import GeometricRepresentation


@dataclass
class StructureMorphism:
    source_id: str
    target_id: str
    mapping: Callable[[Any], Any]
    preserves_features: frozenset[str]
    name: str = "unnamed"

    def apply(self, source: GeometricRepresentation,
              target: GeometricRepresentation):
        if source.subject_id != self.source_id or target.subject_id != self.target_id:
            raise ValueError("Morphism endpoints do not match supplied objects")
        for feature_id in self.preserves_features:
            if feature_id not in source.features or feature_id not in target.features:
                raise ValueError(f"Missing preserved feature: {feature_id}")
            expected = self.mapping(source.features[feature_id].value)
            actual = target.features[feature_id].value
            if expected != actual:
                raise ValueError(f"Feature preservation failed: {feature_id}")
        return True


def compose(first: StructureMorphism, second: StructureMorphism) -> StructureMorphism:
    """Compose A->B and B->C. Only common declared preservation keys survive."""
    if first.target_id != second.source_id:
        raise ValueError("Morphism endpoints are not composable")
    common = first.preserves_features & second.preserves_features
    return StructureMorphism(
        source_id=first.source_id,
        target_id=second.target_id,
        mapping=lambda value: second.mapping(first.mapping(value)),
        preserves_features=common,
        name=f"{second.name}∘{first.name}",
    )


def identity(subject_id: str, feature_ids: set[str]) -> StructureMorphism:
    return StructureMorphism(
        source_id=subject_id,
        target_id=subject_id,
        mapping=lambda value: value,
        preserves_features=frozenset(feature_ids),
        name=f"id[{subject_id}]",
    )
