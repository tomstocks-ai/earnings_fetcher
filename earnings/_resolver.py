"""
Resolve a stock ticker to the SEC's Central Index Key (CIK).
"""

from __future__ import annotations

from ._constants import COMPANY_TICKERS_URL
from ._models import Company
from ._session import SECSession


def resolve_ticker(ticker: str, session: SECSession) -> Company:
    """
    Look up *ticker* in the SEC company-tickers JSON and return a
    :class:`Company` with the 10-digit CIK and official company name.

    Raises ``ValueError`` if the ticker is not found.
    """
    data: dict = session.get_json(COMPANY_TICKERS_URL)
    upper = ticker.upper()

    for entry in data.values():
        if entry.get("ticker", "").upper() == upper:
            cik = str(entry["cik_str"]).zfill(10)
            name = entry.get("title", upper)
            return Company(ticker=upper, cik=cik, name=name)

    raise ValueError(
        f"Ticker '{ticker}' not found in the SEC company-tickers file.  "
        f"Make sure the symbol is correct and the company files with the SEC."
    )
