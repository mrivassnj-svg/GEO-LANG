"""Small in-memory registries with referential-integrity checks."""
from .model import (
    LanguageSpecification, ImplementationArtifact, LanguageProfile,
    ExecutionConfiguration, FeatureDefinition,
)


class Registry:
    def __init__(self):
        self.specifications = {}
        self.implementations = {}
        self.profiles = {}
        self.configurations = {}
        self.features = {}

    def add_specification(self, item: LanguageSpecification):
        self._unique(self.specifications, item.id, item)

    def add_implementation(self, item: ImplementationArtifact):
        self._unique(self.implementations, item.id, item)

    def add_profile(self, item: LanguageProfile):
        if item.implementation_id not in self.implementations:
            raise ValueError("Profile references an unknown implementation")
        if item.specification_id not in self.specifications:
            raise ValueError("Profile references an unknown specification")
        self._unique(self.profiles, item.id, item)

    def add_configuration(self, item: ExecutionConfiguration):
        if item.implementation_id not in self.implementations:
            raise ValueError("Configuration references an unknown implementation")
        if item.profile_id not in self.profiles:
            raise ValueError("Configuration references an unknown profile")
        profile = self.profiles[item.profile_id]
        if profile.implementation_id != item.implementation_id:
            raise ValueError("Configuration and profile implementation IDs differ")
        self._unique(self.configurations, item.id, item)

    def add_feature(self, item: FeatureDefinition):
        self._unique(self.features, item.id, item)

    @staticmethod
    def _unique(mapping, key, value):
        if key in mapping:
            raise ValueError(f"Duplicate immutable ID: {key}")
        mapping[key] = value
