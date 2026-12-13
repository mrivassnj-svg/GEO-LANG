"""Core GEO-LANG ontology records and validation."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping


class EvidenceStatus(str, Enum):
    VERIFIED = "verified"
    DERIVED = "derived"
    EMPIRICAL = "empirical"
    INFERRED = "inferred"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"
    CONFLICTING = "conflicting"


class FeatureType(str, Enum):
    SCALAR = "scalar"
    CATEGORICAL = "categorical"
    SET = "set"
    RELATION = "relation"
    GRAPH = "graph"
    SEMANTIC = "semantic"


@dataclass(frozen=True)
class LanguageSpecification:
    id: str
    name: str
    version: str
    authority: str = "unspecified"


@dataclass(frozen=True)
class ImplementationArtifact:
    id: str
    product: str
    version: str
    build_fingerprint: str
    target: str = "unspecified"


@dataclass(frozen=True)
class LanguageProfile:
    id: str
    implementation_id: str
    specification_id: str
    profile_name: str
    configuration: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ExecutionConfiguration:
    id: str
    implementation_id: str
    profile_id: str
    target: str
    runtime: str
    settings: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class FeatureDefinition:
    id: str
    name: str
    feature_type: FeatureType
    description: str


@dataclass(frozen=True)
class FeatureRecord:
    feature_id: str
    value: Any
    evidence_status: EvidenceStatus
    provenance: str = ""
    notes: str = ""


@dataclass
class GeometricRepresentation:
    subject_id: str
    schema_version: str = "0.5"
    features: dict[str, FeatureRecord] = field(default_factory=dict)
    relationships: list[tuple[str, str, str]] = field(default_factory=list)

    def add_feature(self, definition: FeatureDefinition, record: FeatureRecord) -> None:
        if definition.id != record.feature_id:
            raise ValueError("Feature definition ID must match feature record ID")
        validate_value(definition.feature_type, record.value, record.evidence_status)
        self.features[definition.id] = record

    def project(self, feature_ids: set[str], new_version: str | None = None):
        """Return a projection; does not mutate the original representation."""
        projected = GeometricRepresentation(
            subject_id=self.subject_id,
            schema_version=new_version or self.schema_version,
            features={k: v for k, v in self.features.items() if k in feature_ids},
            relationships=[
                r for r in self.relationships
                if r[0] in feature_ids and r[2] in feature_ids
            ],
        )
        return projected


def validate_value(feature_type: FeatureType, value: Any,
                   status: EvidenceStatus) -> None:
    if status in (EvidenceStatus.UNKNOWN, EvidenceStatus.NOT_APPLICABLE):
        if value is not None:
            raise ValueError("Unknown and not-applicable records must use value=None")
        return
    if value is None:
        raise ValueError("Applicable, evidenced records require a value")
    if feature_type == FeatureType.SCALAR and not isinstance(value, (int, float)):
        raise TypeError("Scalar feature requires int or float")
    if feature_type == FeatureType.CATEGORICAL and not isinstance(value, str):
        raise TypeError("Categorical feature requires a string")
    if feature_type == FeatureType.SET and not isinstance(value, (set, frozenset, list, tuple)):
        raise TypeError("Set feature requires a set-like value")
    if feature_type == FeatureType.RELATION:
        if not isinstance(value, (set, frozenset, list, tuple)):
            raise TypeError("Relation feature requires a collection of pairs")
        if any(not isinstance(pair, (tuple, list)) or len(pair) != 2 for pair in value):
            raise TypeError("Each relation element must be a pair")
    if feature_type == FeatureType.GRAPH:
        if not isinstance(value, dict) or not {"nodes", "edges"} <= set(value):
            raise TypeError("Graph feature requires {'nodes': ..., 'edges': ...}")
    # Semantic values are intentionally opaque in this prototype.
