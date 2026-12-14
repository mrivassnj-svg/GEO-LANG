"""
provenance.py — Term provenance and cross-implementation name alignment.

GEO-LANG v0.6 uses a canonical vocabulary for each feature dimension.  When
corpus entries are created, raw implementation-specific names are normalised
to canonical terms.  This module makes those normalisations a first-class,
verifiable, and queryable artefact rather than a free-text note.

Data model
----------
TermMapping:
    Records that one canonical GEO-LANG term corresponds to a specific
    native name used inside a particular implementation, with a source.

    Example: GCC calls its mid-level IR "GIMPLE"; GEO-LANG calls it "MIR".
    TermMapping(canonical="MIR", native="GIMPLE",
                source="GCC internals §12; https://gcc.gnu.org/onlinedocs/gccint/")

ProvenanceIndex:
    Built from a Corpus.  Provides two query directions:
      - by_impl(impl_id, dim_id)  → List[TermMapping] for one implementation
      - align(canonical_term)     → Dict[impl_id, str] native name per impl
      - align_all(dim_id)         → all alignments for every term in a dimension
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .corpus import Corpus


# ---------------------------------------------------------------------------
# TermMapping — single normalisation record
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TermMapping:
    """
    Maps one canonical GEO-LANG term to the name the implementation uses.

    Parameters
    ----------
    canonical:
        The GEO-LANG canonical term (must be in the taxonomy for the dimension).
    native:
        The name used inside the implementation's own codebase or documentation.
        May be identical to ``canonical`` when the implementation already uses
        the canonical name.
    source:
        Citation: paper, manual section, source file path, or URL.
    note:
        Optional clarifying remark about the mapping.
    """

    canonical: str
    native: str
    source: str
    note: str = ""

    def to_dict(self) -> dict:
        d: dict = {
            "canonical": self.canonical,
            "native": self.native,
            "source": self.source,
        }
        if self.note:
            d["note"] = self.note
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "TermMapping":
        return cls(
            canonical=d["canonical"],
            native=d["native"],
            source=d["source"],
            note=d.get("note", ""),
        )

    def __str__(self) -> str:
        eq = "=" if self.canonical == self.native else "≅"
        return f"{self.native!r} {eq} {self.canonical!r}  [{self.source}]"


# ---------------------------------------------------------------------------
# ProvenanceIndex — corpus-wide alignment query engine
# ---------------------------------------------------------------------------

class ProvenanceIndex:
    """
    Builds an index of all TermMappings in a corpus, queryable in two
    directions:

      index.by_impl(impl_id, dim_id) → List[TermMapping]
      index.align(canonical_term)    → Dict[impl_id → native_name]
      index.align_all(dim_id)        → Dict[canonical → Dict[impl_id → native]]
    """

    def __init__(self, corpus: "Corpus") -> None:
        # _by_impl[impl_id][dim_id] = list of TermMapping
        self._by_impl: Dict[str, Dict[str, List[TermMapping]]] = {}
        # _by_canonical[canonical_term] = {impl_id: native_name}
        self._by_canonical: Dict[str, Dict[str, str]] = {}

        for record in corpus:
            impl_id = record.impl_id
            self._by_impl[impl_id] = {}
            for dim_id, mappings in record.term_maps.items():
                self._by_impl[impl_id][dim_id] = list(mappings)
                for tm in mappings:
                    if tm.canonical not in self._by_canonical:
                        self._by_canonical[tm.canonical] = {}
                    self._by_canonical[tm.canonical][impl_id] = tm.native

    def by_impl(self, impl_id: str, dim_id: str) -> List[TermMapping]:
        """Return all TermMappings for one implementation / dimension pair."""
        return self._by_impl.get(impl_id, {}).get(dim_id, [])

    def align(self, canonical_term: str) -> Dict[str, str]:
        """
        Return a mapping of impl_id → native_name for every implementation
        that provides a term mapping for ``canonical_term``.

        Implementations that use the canonical term directly (or have no
        mapping) are not included — only those with an explicit entry.
        """
        return dict(self._by_canonical.get(canonical_term, {}))

    def align_all(self, dim_id: str) -> Dict[str, Dict[str, str]]:
        """
        Return the full alignment table for a dimension.

        Returns: {canonical_term → {impl_id → native_name}}
        Only canonical terms that have at least one mapping entry are included.
        """
        result: Dict[str, Dict[str, str]] = {}
        for impl_id, dims in self._by_impl.items():
            for tm in dims.get(dim_id, []):
                if tm.canonical not in result:
                    result[tm.canonical] = {}
                result[tm.canonical][impl_id] = tm.native
        return result

    def all_canonical_terms(self) -> List[str]:
        """Return every canonical term that appears in at least one mapping."""
        return sorted(self._by_canonical.keys())

    def impl_ids(self) -> List[str]:
        """Return impl_ids that have at least one term mapping."""
        return sorted(self._by_impl.keys())
