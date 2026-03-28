"""
Persist extracted filing text and run summaries to disk.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ._models import Company, ExtractionResult, Filing


def ensure_output_dir(base: str, ticker: str) -> Path:
    """Create ``<base>/<TICKER>/`` and return the Path."""
    p = Path(base) / ticker.upper()
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_text(text: str, directory: Path, filename: str) -> Path:
    """Write *text* to ``<directory>/<filename>.txt`` and return the path."""
    path = (directory / filename.replace("/", "_")).with_suffix(".txt")
    path.write_text(text, encoding="utf-8")
    return path


def save_summary(result: ExtractionResult, directory: Path) -> Path:
    """Write a JSON summary of the extraction run."""
    payload = {
        "ticker": result.company.ticker,
        "companyName": result.company.name,
        "cik": result.company.cik,
        "extractedAt": datetime.now().isoformat(),
        "totalFilings": len(result.filings),
        "filings": [
            {
                "form": f.form,
                "filingDate": f.filing_date,
                "description": f.description,
                "primaryDocumentUrl": f.primary_document_url,
                "savedTo": f.saved_to or "",
                "documentCount": len(f.documents),
            }
            for f in result.filings
        ],
        "transcriptSearchHits": result.transcript_hits,
    }
    path = directory / "summary.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path
