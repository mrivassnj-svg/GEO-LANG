"""
GEO-LANG v0.8 — Geometric Extensible Ontology for Language ANalysis.

Public surface area:
    from geolang.evidence     import Annotated, EvidenceLevel
    from geolang.model        import FeatureRecord, DIMENSIONS, PipelineGraph, ConcurrencyGraph, EmpiricalMeasurement
    from geolang.taxonomy     import TAXONOMY, unknown_terms
    from geolang.corpus       import Corpus
    from geolang.classify     import ClassificationSummary, summarise_corpus
    from geolang.compare      import compare, compare_all_pairs
    from geolang.export       import export_corpus, export_comparisons
    from geolang.provenance   import TermMapping, ProvenanceIndex
    from geolang.bibliography import BibEntry, Bibliography
    from geolang.extractor    import ConceptExtractor, ExtractionResult
    from geolang.downloader   import Downloader, DownloadReport
    from geolang.cluster      import DistanceMatrix, ClusterProfile, ClusterAssignment,
                                     cut_clusters, classify, export_cluster_definitions
"""

__version__ = "0.8.0"
__all__ = [
    "Annotated", "EvidenceLevel",
    "FeatureRecord", "DIMENSIONS", "PipelineGraph", "ConcurrencyGraph", "EmpiricalMeasurement",
    "EncodingWarning", "EncodingWarningKind",
    "TAXONOMY", "unknown_terms",
    "Corpus",
    "ClassificationSummary", "summarise_corpus",
    "compare", "compare_all_pairs",
    "export_corpus", "export_comparisons",
    "TermMapping", "ProvenanceIndex",
    "BibEntry", "Bibliography",
    "ConceptExtractor", "ExtractionResult",
    "Downloader", "DownloadReport",
    "DistanceMatrix", "ClusterProfile", "ClusterAssignment",
    "ClusterEvent", "StabilityReport",
    "cut_clusters", "classify", "stable_clusters", "export_cluster_definitions",
]
