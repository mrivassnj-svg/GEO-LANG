"""
bibliography.py — Literature reference management for GEO-LANG v0.6.

Loads data/bibliography.json and provides:
  - BibEntry       dataclass for one paper
  - Bibliography   collection with filtering by dimension / implementation
  - export_bibtex  → .bib string
  - export_csv     → CSV string
  - export_json    → clean JSON string
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


# ---------------------------------------------------------------------------
# BibEntry
# ---------------------------------------------------------------------------

@dataclass
class BibEntry:
    id: str                        # short slug, e.g. "hindley-milner-1978"
    title: str
    ability: str                   # e.g. "understanding_type_system"
    dimensions: List[str]          # GEO-LANG dimension IDs this paper covers
    implementations: List[str]     # impl_ids this paper is relevant to
    url: str
    access: str                    # "open" | "paywalled"
    format: str                    # "pdf" | "html"
    doi: Optional[str] = None
    year: Optional[int] = None
    authors: List[str] = field(default_factory=list)
    notes: str = ""

    # ── Convenience ──────────────────────────────────────────────────────────

    @property
    def is_open(self) -> bool:
        return self.access == "open"

    @property
    def cite_key(self) -> str:
        """BibTeX citation key derived from id."""
        return self.id.replace("-", "_")

    def to_bibtex(self) -> str:
        lines = [f"@misc{{{self.cite_key},"]
        if self.authors:
            lines.append(f"  author = {{{' and '.join(self.authors)}}},")
        lines.append(f"  title  = {{{self.title}}},")
        if self.year:
            lines.append(f"  year   = {{{self.year}}},")
        if self.doi:
            lines.append(f"  doi    = {{{self.doi}}},")
        lines.append(f"  url    = {{{self.url}}},")
        if self.notes:
            lines.append(f"  note   = {{{self.notes}}},")
        lines.append("}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "cite_key": self.cite_key,
            "title": self.title,
            "authors": self.authors,
            "year": self.year,
            "ability": self.ability,
            "dimensions": self.dimensions,
            "implementations": self.implementations,
            "access": self.access,
            "format": self.format,
            "doi": self.doi,
            "url": self.url,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "BibEntry":
        return cls(
            id=d["id"],
            title=d["title"],
            ability=d.get("ability", ""),
            dimensions=d.get("dimensions", []),
            implementations=d.get("implementations", []),
            url=d.get("url", ""),
            access=d.get("access", "unknown"),
            format=d.get("format", "unknown"),
            doi=d.get("doi"),
            year=d.get("year"),
            authors=d.get("authors", []),
            notes=d.get("notes", ""),
        )


# ---------------------------------------------------------------------------
# Bibliography
# ---------------------------------------------------------------------------

class Bibliography:
    """Ordered collection of BibEntry objects with filtering and export."""

    def __init__(self, entries: Optional[List[BibEntry]] = None) -> None:
        self._entries: List[BibEntry] = list(entries or [])

    # ── Collection interface ─────────────────────────────────────────────────

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self):
        return iter(self._entries)

    def __getitem__(self, entry_id: str) -> BibEntry:
        for e in self._entries:
            if e.id == entry_id:
                return e
        raise KeyError(entry_id)

    # ── Filtering ────────────────────────────────────────────────────────────

    def for_dimension(self, dim_id: str) -> "Bibliography":
        """Return entries that cover a given dimension."""
        return Bibliography([e for e in self._entries if dim_id in e.dimensions])

    def for_implementation(self, impl_id: str) -> "Bibliography":
        """Return entries relevant to a given implementation."""
        return Bibliography([e for e in self._entries if impl_id in e.implementations])

    def open_access(self) -> "Bibliography":
        """Return only open-access entries."""
        return Bibliography([e for e in self._entries if e.is_open])

    def paywalled(self) -> "Bibliography":
        """Return only paywalled entries (need DOI resolution)."""
        return Bibliography([e for e in self._entries if not e.is_open])

    def by_ability(self, ability: str) -> "Bibliography":
        return Bibliography([e for e in self._entries if e.ability == ability])

    # ── Summary ──────────────────────────────────────────────────────────────

    def summary(self) -> dict:
        open_count = sum(1 for e in self._entries if e.is_open)
        dims: Dict[str, int] = {}
        for e in self._entries:
            for d in e.dimensions:
                dims[d] = dims.get(d, 0) + 1
        return {
            "total": len(self._entries),
            "open_access": open_count,
            "paywalled": len(self._entries) - open_count,
            "dimensions_covered": dims,
        }

    # ── Export ───────────────────────────────────────────────────────────────

    def export_bibtex(self, path: Optional[Path] = None) -> str:
        """Export all entries as a BibTeX .bib string."""
        text = "\n\n".join(e.to_bibtex() for e in self._entries)
        if path is not None:
            Path(path).write_text(text, encoding="utf-8")
        return text

    def export_csv(self, path: Optional[Path] = None) -> str:
        """Export as CSV with one row per entry."""
        buf = io.StringIO()
        fieldnames = ["id", "title", "authors", "year", "ability",
                      "dimensions", "implementations", "access",
                      "format", "doi", "url", "notes"]
        writer = csv.DictWriter(buf, fieldnames=fieldnames)
        writer.writeheader()
        for e in self._entries:
            row = e.to_dict()
            row["authors"] = "; ".join(e.authors)
            row["dimensions"] = "; ".join(e.dimensions)
            row["implementations"] = "; ".join(e.implementations)
            writer.writerow({k: row[k] for k in fieldnames})
        text = buf.getvalue()
        if path is not None:
            Path(path).write_text(text, encoding="utf-8")
        return text

    def export_json(self, path: Optional[Path] = None) -> str:
        """Export as clean JSON."""
        payload = {
            "geolang_version": "0.6",
            "entries": [e.to_dict() for e in self._entries],
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        if path is not None:
            Path(path).write_text(text, encoding="utf-8")
        return text

    # ── Loading ──────────────────────────────────────────────────────────────

    @classmethod
    def load(cls, path: Path) -> "Bibliography":
        with Path(path).open(encoding="utf-8") as fh:
            d = json.load(fh)
        return cls([BibEntry.from_dict(e) for e in d.get("entries", [])])

    def __repr__(self) -> str:
        return f"Bibliography({len(self._entries)} entries)"
