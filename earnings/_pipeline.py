"""
High-level extraction pipeline — wires resolver → fetcher → writer.
"""

from __future__ import annotations

from ._constants import DEFAULT_MAX_TEXT_CHARS, EXHIBIT_KEYWORDS
from ._fetcher import (
    fetch_document_text,
    fetch_filing_documents,
    fetch_filings,
    search_transcripts,
)
from ._models import ExtractionResult, Filing
from ._resolver import resolve_ticker
from ._session import SECSession
from ._writer import ensure_output_dir, save_summary, save_text


def extract(
    ticker: str,
    *,
    form_types: frozenset[str],
    years: int,
    output_dir: str,
    download: bool = True,
    include_transcripts: bool = False,
    max_filings: int = 20,
    user_agent: str | None = None,
) -> ExtractionResult:
    """
    Run the full pipeline:

    1. Resolve *ticker* → CIK
    2. Fetch filing metadata
    3. For each filing, discover documents (index page)
    4. Optionally download document text
    5. Optionally search for earnings-call transcripts
    6. Write summary JSON

    Returns an :class:`ExtractionResult`.
    """
    with SECSession(user_agent=user_agent) as session:
        # -- resolve ----------------------------------------------------------
        _log(1, f"Resolving ticker '{ticker}' …")
        company = resolve_ticker(ticker, session)
        _log(1, f"Found: {company.name}  (CIK {company.cik})")

        # -- filing list ------------------------------------------------------
        _log(2, "Fetching filing history …")
        filings = fetch_filings(
            company, session, form_types=form_types, years=years,
        )
        _log(
            2,
            f"Found {len(filings)} filings "
            f"(forms: {', '.join(sorted(form_types))}, last {years} yr)",
        )
        filings = filings[:max_filings]

        if not filings:
            _log(2, "No matching filings — try broadening --forms or --years.")
            return ExtractionResult(
                company=company, filings=[], output_dir=output_dir,
            )

        out = ensure_output_dir(output_dir, company.ticker)

        # -- per-filing processing --------------------------------------------
        _log(3, f"Processing {len(filings)} filings …")
        for idx, filing in enumerate(filings, 1):
            _log_filing(idx, len(filings), filing)

            docs = fetch_filing_documents(company, filing, session)
            filing.documents = docs
            if docs:
                print(f"      {len(docs)} documents in this filing")

            if download:
                _download_primary(filing, out, session)
                _download_exhibits(filing, out, session)

        # -- transcript search ------------------------------------------------
        transcript_hits = 0
        if include_transcripts:
            _log(4, "Searching EFTS for earnings-call transcripts …")
            hits = search_transcripts(company.ticker, session, years=years)
            transcript_hits = len(hits)
            _log(4, f"{transcript_hits} transcript search hits")
        else:
            _log(4, "Transcript search skipped (use --transcript to enable)")

        # -- summary ----------------------------------------------------------
        result = ExtractionResult(
            company=company,
            filings=filings,
            transcript_hits=transcript_hits,
            output_dir=str(out),
        )
        summary_path = save_summary(result, out)
        _log(5, f"Summary → {summary_path}")

    return result


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _download_primary(filing: Filing, out, session: SECSession) -> None:
    text = fetch_document_text(
        filing.primary_document_url, session, max_chars=DEFAULT_MAX_TEXT_CHARS,
    )
    filename = f"{filing.safe_prefix}_{filing.primary_document}"
    path = save_text(text, out, filename)
    filing.saved_to = str(path)
    print(f"      Saved → {path.name} ({len(text):,} chars)")


def _download_exhibits(filing: Filing, out, session: SECSession) -> None:
    for doc in filing.documents:
        combined = (doc.description + " " + doc.name).lower()
        if not any(kw in combined for kw in EXHIBIT_KEYWORDS):
            continue
        filename = f"{filing.safe_prefix}_{doc.name}"
        dest = out / filename.replace("/", "_")
        if dest.with_suffix(".txt").exists():
            continue
        text = fetch_document_text(
            doc.url, session, max_chars=DEFAULT_MAX_TEXT_CHARS,
        )
        path = save_text(text, out, filename)
        print(f"      Saved → {path.name} ({len(text):,} chars)")


def _log(step: int, msg: str) -> None:
    print(f"[{step}/5] {msg}")


def _log_filing(idx: int, total: int, f: Filing) -> None:
    print(f"\n  [{idx}/{total}] {f.form}  filed {f.filing_date}  — {f.description}")
