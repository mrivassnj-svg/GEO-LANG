"""
export.py — Deterministic JSON export for GEO-LANG v0.6.

Provides stable, diff-friendly JSON output:
  - Keys are always sorted alphabetically.
  - frozensets / sets → sorted lists.
  - Floats are rounded to 6 decimal places to avoid floating-point noise.
  - Comparison results are exportable alongside corpus data.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, List, Optional, Union

from .compare import ComparisonResult
from .corpus import Corpus


# ---------------------------------------------------------------------------
# Custom JSON encoder
# ---------------------------------------------------------------------------

class GeoLangEncoder(json.JSONEncoder):
    """JSON encoder that handles GEO-LANG domain types deterministically."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, (frozenset, set)):
            return sorted(obj)
        return super().default(obj)

    def encode(self, obj: Any) -> str:
        return super().encode(self._normalise(obj))

    def _normalise(self, obj: Any) -> Any:
        if isinstance(obj, dict):
            return {k: self._normalise(v) for k, v in sorted(obj.items())}
        if isinstance(obj, (frozenset, set)):
            return sorted(self._normalise(v) for v in obj)
        if isinstance(obj, list):
            return [self._normalise(v) for v in obj]
        if isinstance(obj, float):
            return round(obj, 6)
        return obj


def _dumps(obj: Any) -> str:
    return json.dumps(obj, cls=GeoLangEncoder, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Corpus export
# ---------------------------------------------------------------------------

def export_corpus(corpus: Corpus, path: Optional[Union[Path, str]] = None) -> str:
    """
    Serialise the corpus to deterministic JSON.

    If ``path`` is given the result is written to that file and the JSON
    string is also returned.
    """
    raw = corpus.to_dict()
    text = _dumps(raw)
    if path is not None:
        Path(path).write_text(text, encoding="utf-8")
    return text


# ---------------------------------------------------------------------------
# Comparison report export
# ---------------------------------------------------------------------------

def _comparison_to_dict(result: ComparisonResult) -> dict:
    dimensions = []
    for dc in result.dimensions:
        entry: dict = {
            "dimension_id": dc.dimension_id,
            "level_a": dc.level_a.value,
            "level_b": dc.level_b.value,
        }
        if dc.similarity is not None:
            entry["similarity"] = round(dc.similarity, 6)
        else:
            entry["skipped_reason"] = dc.skipped_reason
        dimensions.append(entry)

    return {
        "impl_id_a": result.impl_id_a,
        "impl_id_b": result.impl_id_b,
        "include_inferred": result.include_inferred,
        "score": round(result.score, 6) if result.score is not None else None,
        "compared_dimensions": len(result.compared_dimensions),
        "total_dimensions": len(result.dimensions),
        "dimensions": dimensions,
    }


def export_comparisons(
    results: List[ComparisonResult],
    path: Optional[Union[Path, str]] = None,
) -> str:
    """
    Serialise a list of ComparisonResult objects to deterministic JSON.

    If ``path`` is given the result is written to that file.
    """
    payload = {
        "geolang_version": "0.6",
        "comparisons": [_comparison_to_dict(r) for r in results],
    }
    text = _dumps(payload)
    if path is not None:
        Path(path).write_text(text, encoding="utf-8")
    return text


# ---------------------------------------------------------------------------
# Combined report
# ---------------------------------------------------------------------------

def export_full_report(
    corpus: Corpus,
    results: List[ComparisonResult],
    path: Optional[Union[Path, str]] = None,
) -> str:
    """
    Export corpus data and comparison results as a single JSON document.
    """
    payload = {
        "geolang_version": "0.6",
        "corpus": corpus.to_dict()["implementations"],
        "comparisons": [_comparison_to_dict(r) for r in results],
    }
    text = _dumps(payload)
    if path is not None:
        Path(path).write_text(text, encoding="utf-8")
    return text
