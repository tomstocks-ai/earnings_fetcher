"""
Shared constants for the SEC earnings extractor.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# SEC endpoints (all public, no API key required)
# ---------------------------------------------------------------------------

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
ARCHIVES_URL = "https://www.sec.gov/Archives/edgar/data/{cik_num}/{accession_path}"
FILING_INDEX_URL = (
    "https://www.sec.gov/Archives/edgar/data/{cik_num}/{accession_path}"
    "/{accession_no}-index.htm"
)
EFTS_SEARCH_URL = "https://efts.sec.gov/LATEST/search-index"

# ---------------------------------------------------------------------------
# Networking
# ---------------------------------------------------------------------------

# SEC mandates a descriptive User-Agent with real contact info.
# Override via SEC_USER_AGENT env var or --user-agent flag.
DEFAULT_USER_AGENT = "EarningsExtractor/1.0 (research@example.com)"

DEFAULT_HEADERS = {
    "Accept-Encoding": "gzip, deflate",
    "Accept": "application/json, text/html, */*",
}

# SEC allows max 10 req/s. 0.12 s ≈ 8 req/s with headroom.
REQUEST_DELAY_SECONDS: float = 0.12
REQUEST_TIMEOUT_SECONDS: int = 30

# ---------------------------------------------------------------------------
# Filing filters
# ---------------------------------------------------------------------------

EARNINGS_FORM_TYPES: frozenset[str] = frozenset(
    {"10-K", "10-Q", "8-K", "6-K", "20-F", "40-F"}
)

# Keywords that flag a document inside a filing as earnings-related
EARNINGS_KEYWORDS: tuple[str, ...] = (
    "earning",
    "quarter",
    "annual",
    "results",
    "press release",
    "transcript",
    "conference call",
    "financial results",
    "revenue",
    "income",
    "report",
    "supplemental",
    "presentation",
    "slides",
)

# Keywords that flag a document as a press release / transcript exhibit
EXHIBIT_KEYWORDS: tuple[str, ...] = (
    "press release",
    "earning",
    "transcript",
    "ex-99",
)

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------

DEFAULT_YEARS: int = 3
DEFAULT_MAX_FILINGS: int = 20
DEFAULT_MAX_TEXT_CHARS: int = 100_000
DEFAULT_OUTPUT_DIR: str = "./sec_output"
