import unittest

from geolang.model import (
    FeatureDefinition, FeatureType, FeatureRecord, EvidenceStatus,
    GeometricRepresentation, LanguageSpecification, ImplementationArtifact,
    LanguageProfile, ExecutionConfiguration,
)
from geolang.registry import Registry
from geolang.category import StructureMorphism, compose, identity


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.definition = FeatureDefinition("F1", "paradigms", FeatureType.SET, "test")
        self.a = GeometricRepresentation("A")
        self.b = GeometricRepresentation("B")
        self.a.add_feature(self.definition, FeatureRecord(
            "F1", {"imperative"}, EvidenceStatus.VERIFIED, "test-source"
        ))
        self.b.add_feature(self.definition, FeatureRecord(
            "F1", {"imperative"}, EvidenceStatus.VERIFIED, "test-source"
        ))

    def test_feature_type_validation(self):
        with self.assertRaises(TypeError):
            self.a.add_feature(self.definition, FeatureRecord(
                "F1", "imperative", EvidenceStatus.VERIFIED
            ))

    def test_unknown_is_not_zero(self):
        scalar = FeatureDefinition("F2", "latency", FeatureType.SCALAR, "test")
        rep = GeometricRepresentation("X")
        rep.add_feature(scalar, FeatureRecord("F2", None, EvidenceStatus.UNKNOWN))
        self.assertIsNone(rep.features["F2"].value)

    def test_projection(self):
        projected = self.a.project({"F1"})
        self.assertEqual(set(projected.features), {"F1"})
        self.assertEqual(set(self.a.features), {"F1"})

    def test_identity_morphism(self):
        morph = identity("A", {"F1"})
        self.assertTrue(morph.apply(self.a, self.a))

    def test_structure_preserving_morphism(self):
        morph = StructureMorphism("A", "B", lambda x: x, frozenset({"F1"}))
        self.assertTrue(morph.apply(self.a, self.b))

    def test_composition(self):
        c = GeometricRepresentation("C")
        c.add_feature(self.definition, FeatureRecord(
            "F1", {"imperative"}, EvidenceStatus.VERIFIED, "test-source"
        ))
        f = StructureMorphism("A", "B", lambda x: x, frozenset({"F1"}), "f")
        g = StructureMorphism("B", "C", lambda x: x, frozenset({"F1"}), "g")
        h = compose(f, g)
        self.assertEqual((h.source_id, h.target_id), ("A", "C"))
        self.assertTrue(h.apply(self.a, c))

    def test_non_composable_morphisms_rejected(self):
        f = StructureMorphism("A", "B", lambda x: x, frozenset(), "f")
        g = StructureMorphism("C", "D", lambda x: x, frozenset(), "g")
        with self.assertRaises(ValueError):
            compose(f, g)


class RegistryTests(unittest.TestCase):
    def test_referential_integrity(self):
        registry = Registry()
        spec = LanguageSpecification("S", "Python", "3.12")
        impl = ImplementationArtifact("I", "CPython", "3.12.7", "fp")
        registry.add_specification(spec)
        registry.add_implementation(impl)
        profile = LanguageProfile("P", "I", "S", "Python profile")
        registry.add_profile(profile)
        config = ExecutionConfiguration("X", "I", "P", "x86_64", "runtime")
        registry.add_configuration(config)
        self.assertIn("X", registry.configurations)

    def test_duplicate_identity_rejected(self):
        registry = Registry()
        item = LanguageSpecification("S", "Python", "3.12")
        registry.add_specification(item)
        with self.assertRaises(ValueError):
            registry.add_specification(item)


if __name__ == "__main__":
    unittest.main()
