"""
Fetch filing metadata, filing indexes, and raw document text from SEC EDGAR.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ._constants import (
    ARCHIVES_URL,
    EFTS_SEARCH_URL,
    FILING_INDEX_URL,
    SUBMISSIONS_URL,
)
from ._models import Company, Filing, FilingDocument
from ._session import SECSession


# ---------------------------------------------------------------------------
# Filing metadata
# ---------------------------------------------------------------------------

def fetch_filings(
    company: Company,
    session: SECSession,
    *,
    form_types: frozenset[str],
    years: int,
) -> list[Filing]:
    """
    Fetch the full submissions JSON for *company* and return only the
    filings whose form type is in *form_types* and whose date falls
    within the last *years* years.
    """
    url = SUBMISSIONS_URL.format(cik=company.cik)
    data = session.get_json(url)
    recent = data.get("filings", {}).get("recent", {})

    cutoff = datetime.now() - timedelta(days=365 * years)
    n = len(recent.get("accessionNumber", []))

    filings: list[Filing] = []
    for i in range(n):
        form = recent["form"][i]
        if form not in form_types:
            continue

        date_str = recent["filingDate"][i]
        if datetime.strptime(date_str, "%Y-%m-%d") < cutoff:
            continue

        accession = recent["accessionNumber"][i]
        primary = recent["primaryDocument"][i]
        desc_list = recent.get("primaryDocDescription", [""] * n)
        desc = desc_list[i] if i < len(desc_list) else ""

        filing = Filing(
            accession_number=accession,
            form=form,
            filing_date=date_str,
            primary_document=primary,
            description=desc,
            primary_document_url=_doc_url(company, accession, primary),
        )
        filings.append(filing)

    return filings


# ---------------------------------------------------------------------------
# Filing index (list of documents inside a single filing)
# ---------------------------------------------------------------------------

def fetch_filing_documents(
    company: Company,
    filing: Filing,
    session: SECSession,
) -> list[FilingDocument]:
    """
    Fetch the filing index page and return all documents / exhibits
    found inside *filing*.
    """
    url = FILING_INDEX_URL.format(
        cik_num=company.cik_num,
        accession_path=filing.accession_path,
        accession_no=filing.accession_number,
    )

    try:
        resp = session.get(url)
    except Exception:
        # Fallback to the directory listing
        alt = ARCHIVES_URL.format(
            cik_num=company.cik_num,
            accession_path=filing.accession_path,
        )
        try:
            resp = session.get(alt)
        except Exception:
            return []

    return _parse_index_html(resp.text, resp.url)


def _parse_index_html(html: str, base_url: str) -> list[FilingDocument]:
    soup = BeautifulSoup(html, "lxml")
    docs: list[FilingDocument] = []

    for row in soup.select("table tr"):
        cells = row.find_all("td")
        if len(cells) < 3:
            continue

        link = None
        for cell in cells:
            link = cell.find("a")
            if link:
                break
        if not link or not link.get("href"):
            continue

        full_url = urljoin(base_url, link["href"])
        name = link.get_text(strip=True)
        desc = cells[1].get_text(strip=True) if len(cells) > 1 else ""
        dtype = cells[3].get_text(strip=True) if len(cells) > 3 else ""

        docs.append(FilingDocument(
            name=name, url=full_url, description=desc, doc_type=dtype,
        ))

    return docs


# ---------------------------------------------------------------------------
# Full-text search (EFTS)
# ---------------------------------------------------------------------------

def search_transcripts(
    ticker: str,
    session: SECSession,
    *,
    years: int = 3,
) -> list[dict]:
    """
    Search the EDGAR full-text index for earnings-call transcripts
    related to *ticker*.  Returns raw hit dicts from the EFTS API.
    """
    start = (datetime.now() - timedelta(days=365 * years)).strftime("%Y-%m-%d")
    end = datetime.now().strftime("%Y-%m-%d")

    all_hits: list[dict] = []
    for phrase in (
        f'"{ticker}" "earnings call transcript"',
        f'"{ticker}" "conference call"',
    ):
        params = {
            "q": phrase,
            "dateRange": "custom",
            "startdt": start,
            "enddt": end,
            "forms": "8-K,6-K",
        }
        try:
            data = session.get_json(EFTS_SEARCH_URL, params=params)
            all_hits.extend(data.get("hits", {}).get("hits", []))
        except Exception:
            pass  # EFTS may be unreachable; non-critical

    return all_hits


# ---------------------------------------------------------------------------
# Document text extraction
# ---------------------------------------------------------------------------

def fetch_document_text(url: str, session: SECSession, *, max_chars: int) -> str:
    """
    Download a filing document and return its text content, stripped
    of HTML/XML markup and collapsed whitespace.
    """
    try:
        resp = session.get(url)
    except Exception as exc:
        return f"[Error downloading {url}: {exc}]"

    ctype = resp.headers.get("Content-Type", "")

    if "html" in ctype or url.endswith((".htm", ".html")):
        text = _html_to_text(resp.text)
    elif "xml" in ctype or url.endswith(".xml"):
        text = _html_to_text(resp.text)
    else:
        text = resp.text

    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text[:max_chars]


def _html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "meta", "link"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _doc_url(company: Company, accession: str, doc_name: str) -> str:
    path = accession.replace("-", "")
    return (
        f"https://www.sec.gov/Archives/edgar/data/"
        f"{company.cik_num}/{path}/{doc_name}"
    )
