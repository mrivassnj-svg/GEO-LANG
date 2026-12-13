"""Run a tiny GEO-LANG v0.5 ontology demonstration."""
from .model import (
    LanguageSpecification, ImplementationArtifact, LanguageProfile,
    ExecutionConfiguration, FeatureDefinition, FeatureType, FeatureRecord,
    EvidenceStatus, GeometricRepresentation,
)
from .registry import Registry


def main():
    registry = Registry()

    spec = LanguageSpecification("SPEC-PY-3.12", "Python", "3.12", "Python Language Reference")
    impl = ImplementationArtifact(
        "IMPL-CPY-3.12.7", "CPython", "3.12.7",
        "demo-fingerprint-cpython-3.12.7", "x86_64-linux"
    )
    profile = LanguageProfile(
        "PROFILE-CPY-PY312", impl.id, spec.id, "Python 3.12 profile",
        {"implementation": "CPython"}
    )
    config = ExecutionConfiguration(
        "EXEC-CPY-PY312-LINUX", impl.id, profile.id,
        "x86_64-linux", "CPython runtime", {"optimization": "default"}
    )

    registry.add_specification(spec)
    registry.add_implementation(impl)
    registry.add_profile(profile)
    registry.add_configuration(config)

    paradigm = FeatureDefinition(
        "F-PARADIGMS", "Supported paradigm labels",
        FeatureType.SET, "Documented paradigm support; illustrative demo data."
    )
    registry.add_feature(paradigm)

    representation = GeometricRepresentation(subject_id=impl.id)
    representation.add_feature(
        paradigm,
        FeatureRecord(
            paradigm.id,
            {"object-oriented", "imperative", "functional"},
            EvidenceStatus.INFERRED,
            provenance="Illustrative seed data; replace with cited evidence."
        )
    )

    print("GEO-LANG Reference Prototype v0.5")
    print(f"Specification: {spec.name} {spec.version}")
    print(f"Implementation: {impl.product} {impl.version}")
    print(f"Profile: {profile.profile_name}")
    print(f"Execution configuration: {config.id}")
    print(f"Feature records: {len(representation.features)}")
    print("Status: demonstration completed (not a validated classification).")


if __name__ == "__main__":
    main()
