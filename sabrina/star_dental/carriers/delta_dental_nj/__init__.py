"""
Delta Dental of New Jersey — Star Dental's Sabrina sheet audited against an
export from the DD NJ provider portal (extension's content_DD_NJ.js).

Built 12/08 as a copy of Star's own `delta_dental_ri/` (the sheet is the one
Star fills in for any Delta plan: same rows, same parser, same conventions),
reading this portal's export through `portals/delta_dental_nj.py`. Only what
the portal states is read; Smile Partners' DD NJ defaults (payer ID and
address, Seat Date, "Not available on website", preventive in max Yes, 4
quads, family deductible 3×, team history pairs) are not Star's (user
decision, 11/30: portal-reading rules only). It is imported only when the
uploaded export is this portal's; a change here reaches no other carrier.
`carriers/__init__.py` explains the layout.
"""

from .spec import core_fields
from .parser import is_sabrina_pdf, parse_sabrina_pdf, sabrina_marker_count
from .audit import (
    STATUS_MATCH,
    STATUS_MISMATCH,
    STATUS_MISSING_IN_SABRINA,
    STATUS_NOT_COMPARABLE,
    STATUS_NOT_IN_PORTAL,
    STATUS_NOT_STATED,
    audit_sabrina_pdf,
    compare_sabrina_to_portal,
)

__all__ = [
    "STATUS_MATCH",
    "STATUS_MISMATCH",
    "STATUS_MISSING_IN_SABRINA",
    "STATUS_NOT_COMPARABLE",
    "STATUS_NOT_IN_PORTAL",
    "STATUS_NOT_STATED",
    "audit_sabrina_pdf",
    "compare_sabrina_to_portal",
    "core_fields",
    "is_sabrina_pdf",
    "parse_sabrina_pdf",
    "sabrina_marker_count",
]
