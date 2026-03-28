"""
CLI interface — powered by cyclopts.

Usage examples::

    earnings AAPL
    earnings SATL --forms 10-K 6-K
    earnings TSLA --years 1 --transcript
    earnings MSFT --output ./reports
    earnings GOOGL --no-download
"""

from __future__ import annotations

import sys
from typing import Annotated

import cyclopts

from ._constants import DEFAULT_MAX_FILINGS, DEFAULT_OUTPUT_DIR, DEFAULT_YEARS, EARNINGS_FORM_TYPES
from ._pipeline import extract

app = cyclopts.App(
    name="earnings",
    help=(
        "Extract SEC earnings reports, press releases, and call transcripts "
        "for any US-listed stock ticker.  Uses free public EDGAR APIs — "
        "no API key required."
    ),
    version="1.0.0",
)


@app.default
def earnings(
    ticker: Annotated[str, cyclopts.Parameter(help="Stock ticker symbol (e.g. AAPL, TSLA, SATL)", name=None)],
    *,
    forms: Annotated[
        list[str] | None,
        cyclopts.Parameter(
            name="--forms",
            help=f"SEC form types to include  [default: {' '.join(sorted(EARNINGS_FORM_TYPES))}]",
        ),
    ] = None,
    years: Annotated[
        int,
        cyclopts.Parameter(help="Years of history to search"),
    ] = DEFAULT_YEARS,
    output: Annotated[
        str,
        cyclopts.Parameter(name=["-o", "--output"], help="Output directory"),
    ] = DEFAULT_OUTPUT_DIR,
    transcript: Annotated[
        bool,
        cyclopts.Parameter(help="Also search EFTS for earnings-call transcripts"),
    ] = False,
    no_download: Annotated[
        bool,
        cyclopts.Parameter(help="List filings only — skip text download"),
    ] = False,
    max_filings: Annotated[
        int,
        cyclopts.Parameter(help="Max filings to process"),
    ] = DEFAULT_MAX_FILINGS,
    user_agent: Annotated[
        str | None,
        cyclopts.Parameter(help="Override the User-Agent sent to SEC"),
    ] = None,
) -> None:
    if ticker is None:
        app.help_print()
        raise SystemExit(0)
    form_set = frozenset(forms) if forms else EARNINGS_FORM_TYPES

    _banner(ticker, form_set, years, output, not no_download)

    try:
        result = extract(
            ticker,
            form_types=form_set,
            years=years,
            output_dir=output,
            download=not no_download,
            include_transcripts=transcript,
            max_filings=max_filings,
            user_agent=user_agent,
        )
    except ValueError as exc:
        print(f"\n  ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
    except KeyboardInterrupt:
        print("\n\n  Interrupted.")
        raise SystemExit(0)

    _report(result)


# ---------------------------------------------------------------------------
# Pretty printing
# ---------------------------------------------------------------------------

def _banner(
    ticker: str,
    forms: frozenset[str],
    years: int,
    output: str,
    download: bool,
) -> None:
    sep = "=" * 70
    print(sep)
    print("  SEC EDGAR Earnings Report & Transcript Extractor")
    print(sep)
    print(f"  Ticker:    {ticker.upper()}")
    print(f"  Forms:     {', '.join(sorted(forms))}")
    print(f"  Years:     {years}")
    print(f"  Output:    {output}")
    print(f"  Download:  {'yes' if download else 'no'}")
    print(sep + "\n")


def _report(result) -> None:
    sep = "=" * 70
    c = result.company
    print(f"\n{sep}")
    print(f"  EXTRACTION COMPLETE: {c.name} ({c.ticker})")
    print(f"  CIK: {c.cik}")
    print(f"  Filings extracted: {len(result.filings)}")
    print(f"  Output: {result.output_dir}")
    print(sep)

    if result.filings:
        print("\n  Filings:")
        for f in result.filings:
            print(f"    {f.filing_date}  {f.form:6s}  {f.description}")
            if f.saved_to:
                from pathlib import Path
                print(f"             → {Path(f.saved_to).name}")

    if result.transcript_hits:
        print(f"\n  Transcript search hits: {result.transcript_hits}")

    print(f"\n  Browse online: https://www.tradingview.com/symbols/"
          f"NASDAQ-{c.ticker}/documents/")


def main():
    app()
