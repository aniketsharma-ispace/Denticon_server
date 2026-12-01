"""
Delta Dental of Rhode Island — Star Dental's Sabrina sheet audited against an
export from the DD RI provider portal (extension's content_DD_RI.js).

Built 11/30 as a copy of Star's own `delta_dental/` (the sheet is the one
Star fills in for any Delta plan: same rows, same parser, same conventions),
reading this portal's export through `portals/delta_dental_ri.py`. Only what
the portal states is read; Smile Partners' DD RI defaults (preventive in max
Yes, 4 quads, ortho deductible 0, COB Standard, family deductible 3×) are not
Star's (user decision, 11/30: portal-reading rules only). It is imported only
when the uploaded export is this portal's; a change here reaches no other
carrier. `carriers/__init__.py` explains the layout.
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
