"""
earnings - Extract SEC earnings reports & transcripts for any ticker.
"""

from ._models import Company, ExtractionResult, Filing, FilingDocument
from ._pipeline import extract

__all__ = [
    "extract",
    "Company",
    "Filing",
    "FilingDocument",
    "ExtractionResult",
]
