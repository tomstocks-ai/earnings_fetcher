"""
Domain models — plain dataclasses, no framework dependency.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Company:
    """Resolved company identity."""

    ticker: str
    cik: str  # 10-digit zero-padded
    name: str

    @property
    def cik_num(self) -> str:
        """CIK without leading zeros (used in URLs)."""
        return self.cik.lstrip("0")


@dataclass(frozen=True, slots=True)
class FilingDocument:
    """A single document (exhibit / attachment) inside a filing."""

    name: str
    url: str
    description: str = ""
    doc_type: str = ""


@dataclass(slots=True)
class Filing:
    """One SEC filing (e.g. a 10-K or 8-K) with its metadata and documents."""

    accession_number: str
    form: str
    filing_date: str  # YYYY-MM-DD
    primary_document: str
    description: str = ""
    primary_document_url: str = ""
    documents: list[FilingDocument] = field(default_factory=list)
    saved_to: str | None = None

    @property
    def accession_path(self) -> str:
        """Accession number with dashes removed (used in URL paths)."""
        return self.accession_number.replace("-", "")

    @property
    def safe_prefix(self) -> str:
        """Filesystem-safe prefix for saved files."""
        date = self.filing_date.replace("-", "")
        form = self.form.replace("/", "-")
        return f"{date}_{form}"


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    """Summary of a full extraction run."""

    company: Company
    filings: list[Filing]
    transcript_hits: int = 0
    output_dir: str = ""
