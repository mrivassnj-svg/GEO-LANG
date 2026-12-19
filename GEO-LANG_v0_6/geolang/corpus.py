"""
corpus.py — Corpus loading, validation, and evidence auditing.

A Corpus is an ordered collection of FeatureRecord objects.  It supports:
  - Loading from / saving to a JSON file
  - Schema validation (all required fields present, evidence levels valid)
  - Evidence auditing (per-implementation and aggregate level distribution)
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Tuple

from .evidence import EvidenceLevel
from .model import DIMENSIONS, ConcurrencyGraph, EmpiricalMeasurement, FeatureRecord, PipelineGraph
from .provenance import ProvenanceIndex, TermMapping
from .taxonomy import TAXONOMY, unknown_terms


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

@dataclass
class ValidationIssue:
    impl_id: str
    dimension_id: Optional[str]
    severity: str          # "error" | "warning"
    message: str

    def __str__(self) -> str:
        dim = f"[{self.dimension_id}]" if self.dimension_id else ""
        return f"[{self.severity.upper()}] {self.impl_id}{dim}: {self.message}"


@dataclass
class ValidationReport:
    issues: List[ValidationIssue] = field(default_factory=list)

    @property
    def errors(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> List[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0

    def __str__(self) -> str:
        if not self.issues:
            return "Validation passed with no issues."
        lines = [str(i) for i in self.issues]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Evidence audit
# ---------------------------------------------------------------------------

@dataclass
class EvidenceAudit:
    """Per-implementation breakdown of evidence level counts."""

    impl_id: str
    counts: Dict[str, int] = field(default_factory=dict)
    total_dimensions: int = 0

    @property
    def coverage(self) -> float:
        """
        Fraction of dimensions that are comparable (usable in comparisons).

        VERIFIED, DERIVED, and EMPIRICAL count toward coverage.
        INFERRED, UNKNOWN, NOT_APPLICABLE, and CONFLICTING do not — they are
        either excluded from default comparisons or represent knowledge gaps /
        documented disagreements that cannot currently be resolved into a
        single comparable value.
        """
        comparable = sum(
            v for k, v in self.counts.items()
            if EvidenceLevel(k).is_comparable()
        )
        return comparable / self.total_dimensions if self.total_dimensions else 0.0

    def __str__(self) -> str:
        parts = ", ".join(f"{k}:{v}" for k, v in sorted(self.counts.items()))
        return f"{self.impl_id}: [{parts}]  coverage={self.coverage:.0%}"


# ---------------------------------------------------------------------------
# Corpus
# ---------------------------------------------------------------------------

class Corpus:
    """
    An ordered collection of FeatureRecord objects with validation and audit.
    """

    FORMAT_VERSION = "0.6"

    def __init__(self, records: Optional[List[FeatureRecord]] = None) -> None:
        self._records: List[FeatureRecord] = list(records or [])

    # Collection interface --------------------------------------------------

    def add(self, record: FeatureRecord) -> None:
        self._records.append(record)

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self) -> Iterator[FeatureRecord]:
        return iter(self._records)

    def __getitem__(self, impl_id: str) -> FeatureRecord:
        for r in self._records:
            if r.impl_id == impl_id:
                return r
        raise KeyError(impl_id)

    def get(self, impl_id: str) -> Optional[FeatureRecord]:
        try:
            return self[impl_id]
        except KeyError:
            return None

    @property
    def impl_ids(self) -> List[str]:
        return [r.impl_id for r in self._records]

    # Serialisation ---------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "geolang_version": self.FORMAT_VERSION,
            "implementations": [r.to_dict() for r in self._records],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Corpus":
        records = [FeatureRecord.from_dict(r) for r in d.get("implementations", [])]
        return cls(records)

    def save(self, path: Path | str) -> None:
        path = Path(path)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2, sort_keys=True, ensure_ascii=False)

    @classmethod
    def load(cls, path: Path | str) -> "Corpus":
        path = Path(path)
        with path.open("r", encoding="utf-8") as fh:
            d = json.load(fh)
        return cls.from_dict(d)

    # Merge / overlay -------------------------------------------------------

    def merge(self, other: "Corpus") -> "Corpus":
        """
        Return a new Corpus that overlays ``other``'s features onto ``self``.

        For each impl_id present in both corpora, the returned record contains
        all features from ``self`` **plus** any additional features from
        ``other`` that are absent in ``self``.  Dimensions present in both are
        taken from ``self`` (structural data takes precedence over empirical
        overlays unless you reverse the argument order).

        Impl_ids present only in ``other`` are appended as-is.
        """
        merged: List[FeatureRecord] = []
        other_ids = {r.impl_id: r for r in other}

        for record in self._records:
            overlay = other_ids.get(record.impl_id)
            if overlay is None:
                merged.append(record)
            else:
                # Combine features: self wins on conflicts
                combined = dict(overlay.features)   # start with other
                combined.update(record.features)    # self overwrites
                from dataclasses import replace as _r
                merged.append(FeatureRecord(
                    impl_id=record.impl_id,
                    name=record.name,
                    research_focus=record.research_focus,
                    features=combined,
                    metadata={**overlay.metadata, **record.metadata},
                ))

        # Append records only in other
        self_ids = {r.impl_id for r in self._records}
        for record in other:
            if record.impl_id not in self_ids:
                merged.append(record)

        return Corpus(merged)

    # Validation ------------------------------------------------------------

    def validate(self) -> ValidationReport:
        report = ValidationReport()
        seen_ids: set[str] = set()

        for record in self._records:
            # Duplicate impl_ids
            if record.impl_id in seen_ids:
                report.issues.append(ValidationIssue(
                    record.impl_id, None, "error",
                    "Duplicate impl_id in corpus."
                ))
            seen_ids.add(record.impl_id)

            # Required top-level fields
            for attr in ("impl_id", "name", "research_focus"):
                if not getattr(record, attr, None):
                    report.issues.append(ValidationIssue(
                        record.impl_id, None, "error",
                        f"Missing required field '{attr}'."
                    ))

            # Dimension coverage
            for dim_id in DIMENSIONS:
                ann = record.features.get(dim_id)
                if ann is None:
                    report.issues.append(ValidationIssue(
                        record.impl_id, dim_id, "warning",
                        "Dimension not present; treated as UNKNOWN."
                    ))
                    continue

                # Level must be a valid EvidenceLevel
                try:
                    EvidenceLevel(ann.level)
                except ValueError:
                    report.issues.append(ValidationIssue(
                        record.impl_id, dim_id, "error",
                        f"Invalid evidence level: {ann.level!r}."
                    ))

                # CONFLICTING entries legitimately carry conflicting_values —
                # do not warn about them.  Other sentinel levels should not
                # carry a primary value.
                if (ann.level.is_absent()
                        and ann.level is not EvidenceLevel.CONFLICTING
                        and ann.value not in (None, "", [])):
                    report.issues.append(ValidationIssue(
                        record.impl_id, dim_id, "warning",
                        f"Level {ann.level.value} carries a non-null value."
                    ))

                # CONFLICTING should document its claims via conflicting_values
                if (ann.level is EvidenceLevel.CONFLICTING
                        and not ann.conflicting_values):
                    report.issues.append(ValidationIssue(
                        record.impl_id, dim_id, "warning",
                        "CONFLICTING entry has no conflicting_values list; "
                        "the disagreement is not documented."
                    ))

                # EMPIRICAL must carry an EmpiricalMeasurement value with metrics
                if ann.level is EvidenceLevel.EMPIRICAL:
                    if not isinstance(ann.value, EmpiricalMeasurement):
                        report.issues.append(ValidationIssue(
                            record.impl_id, dim_id, "error",
                            "EMPIRICAL entry value must be an EmpiricalMeasurement "
                            "(a dict with 'description' and 'metrics' keys). "
                            f"Got: {type(ann.value).__name__}"
                        ))
                    elif not ann.value.metrics:
                        report.issues.append(ValidationIssue(
                            record.impl_id, dim_id, "warning",
                            "EMPIRICAL entry has an empty metrics dict; "
                            "no measurements are recorded."
                        ))
                    if not ann.source and not ann.note:
                        report.issues.append(ValidationIssue(
                            record.impl_id, dim_id, "warning",
                            "EMPIRICAL entry has neither source nor note; "
                            "provenance is undocumented."
                        ))

                # Taxonomy check: warn on unknown terms in set-valued dims
                # (skip EmpiricalMeasurement — it doesn't use term sets)
                if (ann.level.is_comparable()
                        and ann.value is not None
                        and not isinstance(ann.value, EmpiricalMeasurement)):
                    _check_taxonomy(report, record.impl_id, dim_id, ann.value)

            # Term-map validation: every canonical term in a term_map must
            # appear in the actual feature value for that dimension.
            for dim_id, mappings in record.term_maps.items():
                ann = record.features.get(dim_id)
                _check_term_maps(report, record.impl_id, dim_id, ann, mappings)

        return report

    # Provenance index ------------------------------------------------------

    def provenance(self) -> ProvenanceIndex:
        """Return a ProvenanceIndex built from all term_maps in this corpus."""
        return ProvenanceIndex(self)

    # Evidence audit --------------------------------------------------------

    def audit(self) -> List[EvidenceAudit]:
        audits: List[EvidenceAudit] = []
        for record in self._records:
            counts: Dict[str, int] = {lvl.value: 0 for lvl in EvidenceLevel}
            for dim_id in DIMENSIONS:
                ann = record.features.get(dim_id)
                lvl = ann.level.value if ann else EvidenceLevel.UNKNOWN.value
                counts[lvl] = counts.get(lvl, 0) + 1
            audits.append(EvidenceAudit(
                impl_id=record.impl_id,
                counts={k: v for k, v in counts.items() if v > 0},
                total_dimensions=len(DIMENSIONS),
            ))
        return audits

    def print_audit(self) -> None:
        for a in self.audit():
            print(a)

    def __repr__(self) -> str:
        return f"Corpus({[r.impl_id for r in self._records]})"


def _check_taxonomy(
    report: "ValidationReport",
    impl_id: str,
    dim_id: str,
    value,
) -> None:
    """Warn if any value term is not in the canonical taxonomy."""
    vocab = TAXONOMY.get(dim_id)
    if vocab is None:
        return
    # F-COMPILATION uses PipelineGraph — check node names
    if dim_id == "F-COMPILATION":
        if isinstance(value, PipelineGraph):
            bad = [n for n in value.nodes if n not in vocab]
        elif isinstance(value, dict) and "nodes" in value:
            bad = [n for n in value["nodes"] if n not in vocab]
        else:
            # Legacy flat list — check each stage name
            bad = unknown_terms(dim_id, value if isinstance(value, list) else [value])
    # F-CONCURRENCY uses ConcurrencyGraph — check node names
    elif dim_id == "F-CONCURRENCY":
        if isinstance(value, ConcurrencyGraph):
            bad = [n for n in value.nodes if n not in vocab]
        elif isinstance(value, dict) and "nodes" in value:
            bad = [n for n in value["nodes"] if n not in vocab]
        else:
            bad = unknown_terms(dim_id, value if isinstance(value, (list, frozenset, set)) else [value])
    elif isinstance(value, (list, set, frozenset)):
        bad = unknown_terms(dim_id, value)
    elif isinstance(value, str):
        bad = unknown_terms(dim_id, [value])
    else:
        bad = []
    for term in bad:
        report.issues.append(ValidationIssue(
            impl_id, dim_id, "warning",
            f"Unknown taxonomy term: {term!r}. "
            f"Add to taxonomy.py or correct the spelling."
        ))


def _check_term_maps(
    report: "ValidationReport",
    impl_id: str,
    dim_id: str,
    ann,
    mappings: list,
) -> None:
    """
    Validate term_map entries for one implementation/dimension.

    Rules:
    1. Every canonical term must appear in the feature value for that dim.
    2. No duplicate canonical terms within one dim's map.
    3. The 'source' field must be non-empty.
    """
    seen_canonical: set[str] = set()

    # Collect the actual canonical terms present in the feature value
    actual_terms: set[str] = set()
    if ann is not None:
        val = ann.value
        if isinstance(val, (list, set, frozenset)):
            actual_terms = set(val)
        elif isinstance(val, str):
            actual_terms = {val}
        elif isinstance(val, (PipelineGraph, ConcurrencyGraph)):
            actual_terms = set(val.nodes)
        elif ann.level is EvidenceLevel.CONFLICTING and ann.conflicting_values:
            for cv in ann.conflicting_values:
                v = cv.get("value")
                if v:
                    actual_terms.add(v)

    for tm in mappings:
        # Duplicate canonical term
        if tm.canonical in seen_canonical:
            report.issues.append(ValidationIssue(
                impl_id, dim_id, "warning",
                f"term_map has duplicate canonical term: {tm.canonical!r}."
            ))
        seen_canonical.add(tm.canonical)

        # Canonical term not present in feature value
        if actual_terms and tm.canonical not in actual_terms:
            report.issues.append(ValidationIssue(
                impl_id, dim_id, "error",
                f"term_map canonical={tm.canonical!r} not found in feature value "
                f"for {dim_id}. Remove the mapping or correct the canonical term."
            ))

        # Empty source
        if not tm.source:
            report.issues.append(ValidationIssue(
                impl_id, dim_id, "warning",
                f"term_map canonical={tm.canonical!r} has no source citation."
            ))

