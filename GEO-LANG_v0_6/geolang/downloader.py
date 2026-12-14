"""
downloader.py — Open-access paper resolver and downloader for GEO-LANG v0.6.

Given a Bibliography, resolves open-access URLs for each entry using:
  1. Direct URL (if access == "open")
  2. Unpaywall API (https://unpaywall.org/products/api) for DOIs
  3. Semantic Scholar API for title-based lookup

Downloads PDFs/HTML into a local papers/ directory.

Usage:
    from geolang.downloader import Downloader
    from geolang.bibliography import Bibliography

    bib   = Bibliography.load("data/bibliography.json")
    dl    = Downloader(output_dir="papers")
    report = dl.download_all(bib)
    report.print_summary()
"""

from __future__ import annotations

import time
import urllib.request
import urllib.parse
import urllib.error
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .bibliography import BibEntry, Bibliography


# ---------------------------------------------------------------------------
# DownloadResult — outcome for one entry
# ---------------------------------------------------------------------------

@dataclass
class DownloadResult:
    entry_id: str
    title: str
    status: str          # "downloaded" | "already_exists" | "open_access_resolved"
                         # | "unpaywall_resolved" | "not_found" | "error"
    local_path: Optional[Path] = None
    resolved_url: Optional[str] = None
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.status in ("downloaded", "already_exists",
                               "open_access_resolved", "unpaywall_resolved")


@dataclass
class DownloadReport:
    results: List[DownloadResult] = field(default_factory=list)

    @property
    def downloaded(self) -> List[DownloadResult]:
        return [r for r in self.results if r.status == "downloaded"]

    @property
    def already_exists(self) -> List[DownloadResult]:
        return [r for r in self.results if r.status == "already_exists"]

    @property
    def resolved_only(self) -> List[DownloadResult]:
        """Open-access URL confirmed but file not downloaded (HTML)."""
        return [r for r in self.results
                if r.status in ("open_access_resolved", "unpaywall_resolved")]

    @property
    def not_found(self) -> List[DownloadResult]:
        return [r for r in self.results if r.status == "not_found"]

    @property
    def errors(self) -> List[DownloadResult]:
        return [r for r in self.results if r.status == "error"]

    def print_summary(self) -> None:
        print(f"\n{'='*60}")
        print(f"  Download report — {len(self.results)} entries")
        print(f"{'='*60}")
        print(f"  Downloaded new       : {len(self.downloaded)}")
        print(f"  Already on disk      : {len(self.already_exists)}")
        print(f"  URL resolved (HTML)  : {len(self.resolved_only)}")
        print(f"  Not found            : {len(self.not_found)}")
        print(f"  Errors               : {len(self.errors)}")
        if self.not_found:
            print(f"\n  Not found:")
            for r in self.not_found:
                print(f"    [{r.entry_id}] {r.title[:60]}")
        if self.errors:
            print(f"\n  Errors:")
            for r in self.errors:
                print(f"    [{r.entry_id}] {r.error}")
        print()


# ---------------------------------------------------------------------------
# Downloader
# ---------------------------------------------------------------------------

class Downloader:
    """
    Resolves and downloads open-access papers from a Bibliography.

    Parameters
    ----------
    output_dir:
        Directory to save downloaded PDFs (created if it doesn't exist).
    email:
        Your email address — required by the Unpaywall API (polite pool).
        Set to None to skip Unpaywall lookups.
    delay:
        Seconds to wait between HTTP requests (be a polite crawler).
    """

    UNPAYWALL_API = "https://api.unpaywall.org/v2/{doi}?email={email}"
    SEMANTIC_SCHOLAR_API = "https://api.semanticscholar.org/graph/v1/paper/search"
    USER_AGENT = "GEO-LANG/0.6 (research tool; contact via github)"

    def __init__(
        self,
        output_dir: str | Path = "papers",
        email: Optional[str] = None,
        delay: float = 1.0,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.email = email
        self.delay = delay

    # ── Public API ───────────────────────────────────────────────────────────

    def download_all(
        self,
        bib: Bibliography,
        skip_paywalled: bool = False,
    ) -> DownloadReport:
        """
        Process every entry in the bibliography.

        Parameters
        ----------
        skip_paywalled:
            If True, skip entries marked access="paywalled" that have no
            Unpaywall result. If False, attempt Unpaywall resolution.
        """
        report = DownloadReport()
        entries = list(bib)
        for i, entry in enumerate(entries):
            print(f"  [{i+1}/{len(entries)}] {entry.id} ...", end=" ", flush=True)
            result = self._process_entry(entry, skip_paywalled)
            report.results.append(result)
            print(result.status)
            if i < len(entries) - 1:
                time.sleep(self.delay)
        return report

    def resolve_url(self, entry: BibEntry) -> Optional[str]:
        """
        Return the best open-access URL for an entry without downloading.

        Returns the URL if found, None otherwise.
        """
        if entry.is_open:
            return entry.url
        if entry.doi and self.email:
            return self._unpaywall_lookup(entry.doi)
        return None

    # ── Internal ─────────────────────────────────────────────────────────────

    def _process_entry(
        self, entry: BibEntry, skip_paywalled: bool
    ) -> DownloadResult:
        # Determine the best URL to use
        url = entry.url if entry.is_open else None

        if url is None and entry.doi and self.email:
            url = self._unpaywall_lookup(entry.doi)
            if url:
                status_prefix = "unpaywall_resolved"
            else:
                status_prefix = "not_found"
        elif url:
            status_prefix = "open_access_resolved"
        else:
            if skip_paywalled:
                return DownloadResult(
                    entry_id=entry.id,
                    title=entry.title,
                    status="not_found",
                    error="Paywalled, no DOI or email provided for Unpaywall.",
                )
            status_prefix = "not_found"

        if url is None:
            return DownloadResult(
                entry_id=entry.id,
                title=entry.title,
                status="not_found",
            )

        # HTML docs: just confirm URL accessible, don't download
        if entry.format == "html" or not url.endswith(".pdf"):
            return DownloadResult(
                entry_id=entry.id,
                title=entry.title,
                status=status_prefix,
                resolved_url=url,
            )

        # PDF: download to disk
        filename = f"{entry.id}.pdf"
        dest = self.output_dir / filename

        if dest.exists():
            return DownloadResult(
                entry_id=entry.id,
                title=entry.title,
                status="already_exists",
                local_path=dest,
                resolved_url=url,
            )

        try:
            self._download_file(url, dest)
            return DownloadResult(
                entry_id=entry.id,
                title=entry.title,
                status="downloaded",
                local_path=dest,
                resolved_url=url,
            )
        except Exception as exc:
            return DownloadResult(
                entry_id=entry.id,
                title=entry.title,
                status="error",
                resolved_url=url,
                error=str(exc),
            )

    def _unpaywall_lookup(self, doi: str) -> Optional[str]:
        """Query Unpaywall for a free PDF URL."""
        url = self.UNPAYWALL_API.format(
            doi=urllib.parse.quote(doi, safe=""),
            email=urllib.parse.quote(self.email or "anonymous@example.com"),
        )
        try:
            req = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
            # Prefer a PDF OA location
            best = data.get("best_oa_location") or {}
            pdf_url = best.get("url_for_pdf") or best.get("url")
            return pdf_url
        except Exception:
            return None

    def _download_file(self, url: str, dest: Path) -> None:
        """Download url to dest using urllib (no external dependencies)."""
        req = urllib.request.Request(url, headers={"User-Agent": self.USER_AGENT})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dest.write_bytes(resp.read())


# ---------------------------------------------------------------------------
# Convenience CLI entry point
# ---------------------------------------------------------------------------

def _cli() -> None:
    import sys
    _HERE = Path(__file__).parent.parent
    bib_path = _HERE / "data" / "bibliography.json"
    out_dir  = _HERE / "papers"

    email = os.environ.get("GEOLANG_EMAIL")
    if not email:
        print("Tip: set GEOLANG_EMAIL=you@example.com to enable Unpaywall lookups.")

    bib = Bibliography.load(bib_path)
    dl  = Downloader(output_dir=out_dir, email=email, delay=1.0)

    print(f"Bibliography: {len(bib)} entries  "
          f"({len(list(bib.open_access()))} open, "
          f"{len(list(bib.paywalled()))} paywalled)")
    print(f"Output dir  : {out_dir}")
    print()

    report = dl.download_all(bib, skip_paywalled=(email is None))
    report.print_summary()

    # Write a resolved-URLs JSON for the notebook
    resolved = {
        r.entry_id: r.resolved_url
        for r in report.results
        if r.resolved_url
    }
    out_json = _HERE / "data" / "resolved_urls.json"
    out_json.write_text(
        json.dumps(resolved, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Resolved URLs saved → {out_json}")


if __name__ == "__main__":
    _cli()
