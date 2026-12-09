"""
Delta Dental of New Jersey, for Star Dental.

Recognizes the export of the Delta Dental NJ provider portal
(deltadentalnj.com, scraped by the extension's content_D_NJ.js), translates it
into the shared contract Star's readers speak, and applies the corrections
that only make sense for this portal.

Star Dental's own copy (12/08), begun from Smile Partners' module. Only what
the portal states is read (as for Star's DD RI and DD MO, user decision 11/30:
portal-reading rules only). Left out, as Smile Partners' defaults and team
rules rather than portal facts:

  - the payer ID (22189) and claims address Smile supplies when the portal
    prints none;
  - Smile's history pairs (D0120/D0150, D0210/D0330, D1206/D1208, from its DD MO
    team rules) and its one-way D4910 → D1110 / D4342 → D4341 histories. The
    portal's own statements still link histories: an Eligible Benefits row's
    "Similar procedures performed impact frequency limitations - D…" list, and
    a limitation naming another code ("also applies to D0330");
  - age 99 for a covered code whose lines state no age (Smile's 11/05 team
    rule): unstated here. "No age limit" printed on the portal is still 99;
  - Smile's family deductible of three times the individual one, and its
    D4341 "4 quadrants" from the code's own description.

The portal prints dates as "Oct 13, 1986"; the date of birth and the effective
date are restated MM/DD/YYYY here (Smile does that in its Fill Form only).

It is a different export shape from Delta Dental's own provider site
(`delta_dental.py`), the Office Toolkit (`delta_toolkit.py`) and Missouri
(`delta_mo.py`), so it has a module of its own. Nothing here touches another
carrier's path.
"""

import re
from datetime import date, datetime

from .common import _blank_present_end_date


# ═══════════════════════════════════════════════════════════════════════════════
#  DELTA DENTAL OF NEW JERSEY — provider portal export
# ═══════════════════════════════════════════════════════════════════════════════
#
# content_D_NJ.js publishes:
#
#   {
#     "source": "Delta Dental NJ", "state_code": "NJ", "scraped_at": ISO time,
#     "patient_info": {patient_name, subscriber_name, subscriber_number,
#                      date_of_birth, age, coverage_status, effective_date,
#                      eligible_through, coverage_level, payment_level,
#                      cob_coverage_type, plan_type, group_number, group_name,
#                      claim_submit_time_limit_days, benefit_period,
#                      individual_annual_maximum, individual_deductible,
#                      family_deductible,
#                      dependent_eligibility, student_eligibility, ...},
#     "procedure_lookup": [ {code, benefit_class, description, coverage_type,
#                            plan_pays, deductible, frequency, variations[],
#                            treatment_history, tooth_type?}
#                           | {code, status} ],
#     "eligible_benefits": [ {category, rows: [{benefit_class, plan_pays,
#                            deductible, waiting_period, services_and_usage}]} ]
#   }
#
# Every value arrives as the portal printed it, so this module's job is to read
# the printed wording into the compact forms the breakdown sheet uses.

_NJ_WORD_COUNTS = {
    'once': 1, 'twice': 2, 'thrice': 3, 'one': 1, 'two': 2, 'three': 3,
    'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
}

# The orthodontic codes, which carry the plan's orthodontic age.
_NJ_ORTHO_CODES = ('D8010', 'D8070', 'D8080', 'D8090')

# The Eligible Benefits cell's list of codes sharing one frequency limit:
# "Similar procedures performed impact frequency limitations - D0120,D0140".
_NJ_SIMILAR_PROCEDURES_RE = re.compile(
    r'\bimpact\s+(?:the\s+)?frequency\s+limit(?:ation)?s?\s*[-:–—]?\s*'
    r'(D\d{4}(?:\s*[,/]\s*D\d{4})*)',
    re.IGNORECASE)

# The portal's All Networks table is organized by benefit class, while the
# comparison sheet is organized by CDT code.
_NJ_NETWORK_CLASS_BY_CODE = {
    'D2160': 'Amalgam',
    'D2391': 'Amalgam',
    'D2740': 'Dental Crowns',
    'D2950': 'Dental Crowns',
    'D2980': 'Dental Crowns',
    'D3310': 'Endodontics',
    'D4260': 'Surgical Perio',
    'D4341': 'Root Plane/Scale',
    'D5110': 'Dentures and Partials',
    'D5212': 'Dentures and Partials',
    'D6010': 'Implants',
    'D6057': 'Implants',
    'D6058': 'Implants',
    'D6750': 'Fixed Partial Dentures',
    'D7140': 'Simple Extractions',
    'D7210': 'Amalgam',
    'D9243': 'IV Sedation',
    'D9944': 'Occlusal Guard',
}

# Benefit classes on the Eligible Benefits table, including procedure mappings
# confirmed by the portal's "Similar procedures" text.
_NJ_ELIGIBLE_CLASS_BY_CODE = {
    **{
        code: benefit_class
        for code, benefit_class in _NJ_NETWORK_CLASS_BY_CODE.items()
        if code not in {'D2980', 'D6057', 'D6058'}
    },
    'D7210': 'Oral Surgery/Surgical Extractions',
    'D0120': 'Comprehensive and Periodic Exams',
    'D0150': 'Comprehensive and Periodic Exams',
    'D0180': 'Comprehensive and Periodic Exams',
    'D0274': 'Bitewing X-Rays',
    'D9310': 'Consultations',
}

# The Eligible Benefits class row a code falls under, read only where the
# code's own lookup failed or prints no frequency ("N/A"). Its coverage (the
# selected network's % on the All Networks row of that class, or "Not A
# Covered Benefit") and its frequency then stand for the code's (Star UAT
# 12/09, Paul Rigby: D1110 / D1120 Prophylaxis, D1206 Fluoride, D1351
# Sealants, D2391 Posterior Resin, D2740 / D2950 Dental Crowns, D5212
# Dentures and Partials, D6245 Fixed Partial Dentures). The first class the
# export has a row for is used. A code with no class here keeps what its own
# lookup says.
_NJ_CLASS_ROWS_BY_CODE = {
    **{code: (benefit_class,) for code, benefit_class in _NJ_ELIGIBLE_CLASS_BY_CODE.items()},
    'D1110': ('Prophylaxis',),
    'D1120': ('Prophylaxis',),
    'D1206': ('Fluoride',),
    'D1208': ('Fluoride',),
    'D1351': ('Sealants',),
    'D2391': ('Posterior Resin', 'Amalgam'),
    'D6245': ('Fixed Partial Dentures',),
}
_NJ_PREVENTIVE_CODES = {
    'D0120', 'D1110', 'D1120', 'D1206', 'D1208', 'D1330', 'D1351',
    'D1352', 'D1354', 'D1510', 'D1516',
}
_NJ_DIAGNOSTIC_CODES = {
    'D0140', 'D0150', 'D0160', 'D0180', 'D0210', 'D0220', 'D0230',
    'D0240', 'D0272', 'D0274', 'D0277', 'D0330', 'D0350', 'D0364',
    'D0365', 'D0366', 'D0367', 'D0368',
}

_NJ_DATE_RE = re.compile(r'\d{1,2}/\d{1,2}/\d{2,4}')

# The portal's own statuses for a code it will not price (see parseProcedurePane
# in content_D_NJ.js).
_NJ_NOT_COVERED_STATUS_RE = re.compile(r'not covered', re.IGNORECASE)
_NJ_NO_DATA_STATUS_RE = re.compile(r'no procedure code found|invalid procedure code|no data',
                                   re.IGNORECASE)


def _is_dd_nj_portal(raw):
    """Recognize the Delta Dental NJ provider-portal export."""
    if not isinstance(raw, dict) or not isinstance(raw.get('procedure_lookup'), list):
        return False
    if str(raw.get('state_code') or '').upper() == 'NJ':
        return True
    return bool(re.search(r'delta dental\s*(?:of\s+)?(?:nj|new jersey)',
                          str(raw.get('source') or ''), re.IGNORECASE))


# ── small readers ──────────────────────────────────────────────────────────


def _nj_text(value):
    text = re.sub(r'\s+', ' ', str(value or '')).strip()
    return '' if text.upper() in ('N/A', 'NA') else text


def _nj_table_text(value):
    """Collapse layout whitespace without discarding a printed N/A cell."""
    return re.sub(r'\s+', ' ', str(value or '')).strip()


def _nj_pct(value):
    """\"80%\" / \"Plan Pays 80%\" / \"80 %\" -> \"80%\"; '' where none is printed."""
    m = re.search(r'(\d+(?:\.\d+)?)\s*%', str(value or ''))
    if not m:
        return ''
    number = float(m.group(1))
    return f'{number:g}%'


def _nj_money(value):
    """A printed dollar amount as the breakdown prints money; '' where none."""
    text = str(value or '')
    if re.search(r'unlimited|no\s+maximum', text, re.IGNORECASE):
        return '$99,999.00'
    m = re.search(r'\$?\s*(\d[\d,]*(?:\.\d+)?)', text)
    if not m:
        return ''
    try:
        return f"${float(m.group(1).replace(',', '')):,.2f}"
    except ValueError:
        return ''


def _nj_amount(value):
    m = re.search(r'\d[\d,]*(?:\.\d+)?', str(value or ''))
    return float(m.group(0).replace(',', '')) if m else 0.0


def _nj_deductible_values(value):
    """Return the deductible total, paid-to-date, and remaining amounts."""
    total = _nj_money(value)
    if not total:
        return {'total': '', 'used': '', 'remaining': ''}

    amount = r'\$?\s*(\d[\d,]*(?:\.\d{1,2})?)'
    remaining_match = re.search(
        amount + r'\s*(?:remains?|remaining)(?:\s+to\s+be\s+paid)?',
        str(value or ''),
        re.IGNORECASE,
    )
    paid_match = re.search(
        amount + r'\s*(?:paid\s+to\s+date|applied\s+to\s+date)',
        str(value or ''),
        re.IGNORECASE,
    )
    total_amount = _nj_amount(total)
    if remaining_match:
        remaining_amount = float(remaining_match.group(1).replace(',', ''))
        used_amount = total_amount - remaining_amount
    elif paid_match:
        used_amount = float(paid_match.group(1).replace(',', ''))
        remaining_amount = total_amount - used_amount
    else:
        return {'total': total, 'used': '', 'remaining': ''}

    if used_amount < 0 or remaining_amount < 0:
        return {'total': total, 'used': '', 'remaining': ''}
    return {
        'total': total,
        'used': f'${used_amount:,.2f}',
        'remaining': f'${remaining_amount:,.2f}',
    }


def _nj_annual_max_values(value):
    """Read the annual maximum, used amount, and remaining amount."""
    text = str(value or '')
    amount = r'\$?\s*(\d[\d,]*(?:\.\d{1,2})?)'
    maximum_match = re.search(amount + r'\s*max\b', text, re.IGNORECASE)
    if maximum_match:
        total = _nj_money(maximum_match.group(1))
    else:
        total = _nj_money(text)
    if not total:
        return {'total': '', 'used': '', 'remaining': '', 'description': ''}

    total_amount = _nj_amount(total)
    used_match = re.search(amount + r'\s*used\b', text, re.IGNORECASE)
    remaining_match = re.search(amount + r'\s*(?:remaining|left)\b', text, re.IGNORECASE)
    used = ''
    remaining = ''
    if used_match:
        used_amount = float(used_match.group(1).replace(',', ''))
        if 0 <= used_amount <= total_amount:
            used = f'${used_amount:,.2f}'
            remaining = f'${total_amount - used_amount:,.2f}'
    elif remaining_match:
        remaining_amount = float(remaining_match.group(1).replace(',', ''))
        if 0 <= remaining_amount <= total_amount:
            remaining = f'${remaining_amount:,.2f}'
            used = f'${total_amount - remaining_amount:,.2f}'
    return {'total': total, 'used': used, 'remaining': remaining, 'description': ''}


def _nj_missing_tooth_clause(*notes):
    """Read whether a note says the plan has a missing-tooth exclusion."""
    text = ' '.join(str(note) for note in notes if note).lower()
    if not text or not re.search(r'missing[\s-]+tooth', text):
        return ''
    if re.search(
        r'\b(?:does\s+not|doesn.t|do\s+not|no|without|not\s+include(?:s|d)?)\b'
        r'.{0,80}\b(?:include|apply|have|contain)?\s*'
        r'(?:a\s+)?missing[\s-]+tooth\s+(?:clause|exclusion)\b',
        text,
    ) or re.search(
        r'\bmissing[\s-]+tooth\s+(?:clause|exclusion)\b.{0,40}\b'
        r'(?:does\s+not\s+apply|doesn.t\s+apply|not\s+included|no)\b',
        text,
    ):
        return 'No'
    if re.search(
        r'\b(?:include(?:s|d)?|have|contain(?:s|ed)?|apply|applies|applied)\b'
        r'.{0,80}\bmissing[\s-]+tooth\s+(?:clause|exclusion)\b'
        r'|\bmissing[\s-]+tooth\s+(?:clause|exclusion)\b.{0,40}\b'
        r'(?:applies|applied|is\s+included)\b',
        text,
    ):
        return 'Yes'
    return ''


def _nj_selected_network_levels(raw):
    """Resolve selected-network percentages from the mapped All Networks rows."""
    network = str(raw.get('selected_network') or '').strip().lower().replace(' ', '_')
    if network not in {'ppo', 'premier', 'out_of_network'}:
        return {}
    rows = raw.get('eligible_benefits_all_networks') or []
    levels = {}
    for code, benefit_class in _NJ_NETWORK_CLASS_BY_CODE.items():
        row = next(
            (item for item in rows
             if isinstance(item, dict)
             and str(item.get('benefit_class') or '').strip().casefold()
             == benefit_class.casefold()),
            None,
        )
        if not row:
            continue
        value = (row.get('networks') or {}).get(network)
        level = _nj_pct(value)
        if level:
            levels[code] = level
    return levels


def _nj_as_of(raw):
    """The day the portal was read, from the export's timestamp."""
    try:
        return datetime.fromisoformat(
            str(raw.get('scraped_at') or '').replace('Z', '+00:00')).date()
    except ValueError:
        return date.today()


def _nj_dates(text):
    """Every service date printed in a string, in order, without repeats."""
    seen = []
    for d in _NJ_DATE_RE.findall(str(text or '')):
        m = re.fullmatch(r'(\d{1,2})/(\d{1,2})/(\d{2,4})', d)
        month, day, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if year < 100:
            year += 2000
        normalized = f'{month:02d}/{day:02d}/{year}'
        if normalized not in seen:
            seen.append(normalized)
    return seen


def _nj_sort_dates(dates):
    def key(d):
        try:
            return datetime.strptime(d, '%m/%d/%Y')
        except ValueError:
            return datetime.min
    return sorted(dates, key=key, reverse=True)


# ── frequency and age wording ──────────────────────────────────────────────

# "2 per Calendar Year", "1 every 3 Years", "Limited to once per 24 months",
# "2 times per benefit year", "1 per lifetime", "1 per date of service", and
# the lookup's own "1x Per 2 Years -" / "3x Per Day".
_NJ_FREQ_RE = re.compile(
    r'(?P<count>once|twice|thrice|one|two|three|four|five|six|seven|eight|nine|ten|\d+)'
    r'(?:\s*x\b|\s+times?)?\s+(?:per|every|in|within|each)\s+(?:a\s+|an\s+|the\s+)?'
    r'(?:(?P<span>one|two|three|four|five|six|seven|eight|nine|ten|\d+)[\s-]+)?'
    r'(?P<unit>lifetime|calendar\s+years?|benefit\s+years?|plan\s+years?|contract\s+years?|'
    r'(?:service\s+)?years?|months?|days?|date\s+of\s+service|visit)',
    re.IGNORECASE)


def _nj_count(word):
    word = str(word or '').lower()
    return int(word) if word.isdigit() else _NJ_WORD_COUNTS.get(word, 0)


def _nj_frequency(text):
    """
    The portal's frequency line as the compact form the sheet uses.

    "2 per Calendar Year"            -> 2X1Year
    "1 every 3 Years"                -> 1X3Years
    "1 per 24 months"                -> 1X24Months
    "1 per Lifetime"                 -> 1XLifetime
    "1 per date of service"          -> 1X1Day
    nothing printed / "No limit"     -> No Frequency
    not payable                      -> NC

    A wording the pattern does not know is passed through as stated rather than
    guessed at, so the audit reports it as not comparable.
    """
    raw = re.sub(r'\s+', ' ', str(text or '')).strip()
    if not raw or raw.upper() == 'N/A':
        return ''
    low = raw.lower()
    if re.search(r'\b(?:frequency\s*:\s*)?no\s+frequency\b', low):
        return 'No Frequency'
    if re.search(
        r'no\s+(?:frequency\s+)?(?:limit|limitation)|unlimited|'
        r'whenever\s+necessary|as\s+often\s+as\s+necessary',
        low,
    ):
        return 'No Frequency'
    if re.search(r'not\s+a\s+(?:covered\s+)?benefit|not\s+covered', low):
        return 'NC'

    tooth_limit = re.search(
        r'\b(once|twice|thrice|one|two|three|four|five|six|seven|eight|nine|ten|\d+)'
        r'\s+(?:times?\s+)?per\s+tooth\s+every\s+'
        r'(one|two|three|four|five|six|seven|eight|nine|ten|\d+)'
        r'\s+years?\b',
        raw,
        re.IGNORECASE,
    )
    if tooth_limit:
        count = _nj_count(tooth_limit.group(1))
        years = _nj_count(tooth_limit.group(2))
        if count and years:
            return f'{count}X{years}Year' if years == 1 else f'{count}X{years}Years'

    benefit_period_limit = re.search(
        r'\b(once|twice|thrice|one|two|three|four|five|six|seven|eight|nine|ten|\d+)'
        r'\s*(?:times?\s*)?(?:x\s*)?(?:per|in|every)\s+'
        r'(?:each\s+)?benefit\s+period\b',
        raw,
        re.IGNORECASE,
    )
    if benefit_period_limit:
        count = _nj_count(benefit_period_limit.group(1))
        if count:
            return f'{count}X1Year'

    limits = []
    for m in _NJ_FREQ_RE.finditer(raw):
        count = _nj_count(m.group('count'))
        if not count:
            continue
        unit = re.sub(r'\s+', ' ', m.group('unit').lower())
        span = _nj_count(m.group('span')) or 1
        if unit == 'lifetime':
            limits.append(f'{count}XLifetime')
        elif unit in ('date of service', 'visit'):
            limits.append(f'{count}X1Day')
        elif unit.startswith('month'):
            limits.append(f'{count}X{span}Months')
        elif unit.startswith('day'):
            limits.append(f'{count}X{span}Day' if span == 1 else f'{count}X{span}Days')
        else:
            limits.append(f'{count}X{span}Year' if span == 1 else f'{count}X{span}Years')
    if not limits:
        return raw
    # A limit over a period outranks a lifetime one stated beside it.
    periodic = [f for f in limits if not f.endswith('Lifetime')]
    return (periodic or limits)[0]


_NJ_AGE_RANGE_RE = re.compile(
    r'(\d{1,3})\s*(?:to|through|thru|-|–)\s*(?:age\s*)?(\d{1,3})\b', re.IGNORECASE)


def _nj_age_range(text):
    """
    An age wording as the range Star's sheet compares (its ceiling is the
    Age Limit cell; `vocabulary._num_agelimit`):

      "Age limitations: - No age limits" / "Age limit: None"  -> 99
      "Age limitations: - From age 19" / "Age 2 and Over"     -> 19-99 (no ceiling)
      "Age limitations: - Thru age 18"                         -> 0-18
      "3 to 18"                                                -> 3-18

    '' where the wording states no age.
    """
    blob = re.sub(r'\s+', ' ', str(text or '')).strip()
    if not blob or blob.upper() == 'N/A':
        return ''
    if re.search(r'no\s+age\s+limit|age\s+limit\w*\s*:?\s*-?\s*none\b', blob, re.IGNORECASE):
        return '99'
    span = _NJ_AGE_RANGE_RE.search(blob)
    if span:
        low, high = sorted((int(span.group(1)), int(span.group(2))))
        return f'{low}-{high}'
    low = (re.search(r'\bfrom\s+age\s+(\d{1,3})', blob, re.IGNORECASE)
           or re.search(r'\bage\s+(\d{1,3})\s+and\s+(?:over|older|up)', blob, re.IGNORECASE)
           or re.search(r'(\d{1,3})\s*years?\s+and\s+(?:older|over|up)', blob, re.IGNORECASE))
    high = re.search(r'(?:thru|through|up\s+to|under|to)\s+age\s+(\d{1,3})', blob, re.IGNORECASE)
    if low or high:
        return f"{low.group(1) if low else 0}-{high.group(1) if high else 99}"
    return ''


def _nj_age_limit(*texts):
    """
    The age a code's lines state ("Age limitations: - From age 3"), as a range
    (`_nj_age_range`). Only lines that speak of age are read, so a tooth or
    quadrant count elsewhere is never taken for one; none at all is '' (not
    stated, where Smile's sheet records 99).
    """
    for text in texts:
        if re.search(r'\bage', str(text or ''), re.IGNORECASE):
            found = _nj_age_range(text)
            if found:
                return found
    return ''


def _nj_ortho_age(text):
    """The plan's orthodontic age, read off its Eligible Benefits row, as a range."""
    return _nj_age_range(text)


_NJ_MONTH_DATE_FORMATS = ('%b %d, %Y', '%B %d, %Y', '%b %d %Y', '%B %d %Y')


def _nj_mmddyyyy(text):
    """'Oct 13, 1986' / 'January 1, 2026' -> '10/13/1986'; anything else as printed."""
    value = _nj_text(text)
    plain = value.replace('.', '')
    for fmt in _NJ_MONTH_DATE_FORMATS:
        try:
            return datetime.strptime(plain, fmt).strftime('%m/%d/%Y')
        except ValueError:
            continue
    return value


def _nj_deductible_applies(text):
    """
    Whether the deductible comes out of a code's work, read from the portal's
    Deductible line ("Deductible applies", "Deductible does not apply",
    "Subject to deductible", "No deductible").
    """
    low = re.sub(r'\s+', ' ', str(text or '')).lower()
    if not low or low == 'n/a':
        return ''
    if re.search(r'does\s*n[o\']?t\s+apply|not\s+subject|waived|no\s+deductible|\bno\b|\bn/?a\b', low):
        return 'No'
    if re.search(r'applies|subject\s+to|\byes\b', low):
        return 'Yes'
    # A dollar amount stated beside a code means the deductible is in play.
    return 'Yes' if re.search(r'\$\s*\d', low) else ''


def _nj_alternate_benefit(*texts):
    """Whether the portal substitutes another procedure's benefit (a downgrade)."""
    blob = ' '.join(str(t) for t in texts if t)
    return bool(re.search(
        r'alternate\s+benefit|alternative\s+benefit|downgrad|amalgam\s+benefit|'
        r'paid\s+(?:as|at)\s+(?:an?\s+)?amalgam|covered\s+as\s+(?:an?\s+)?amalgam',
        blob, re.IGNORECASE))


def _nj_yes_no(value):
    text = str(value or '').strip().lower()
    if text in ('yes', 'y', 'true'):
        return 'Yes'
    if text in ('no', 'n', 'false'):
        return 'No'
    return ''


def _nj_benefit_period(text):
    """
    The plan's benefit period ("01/01/2026 - 12/31/2026", "Calendar Year") as
    (start date, is-calendar-year).
    """
    raw = str(text or '')
    dates = _nj_dates(raw)
    month_dates = re.findall(
        r'\b(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|'
        r'Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|'
        r'Dec(?:ember)?)\s+(\d{1,2}),?\s+(\d{4})\b',
        raw,
        re.IGNORECASE,
    )
    for month, day, year in month_dates:
        parsed_date = None
        for date_format in ('%b %d %Y', '%B %d %Y'):
            try:
                parsed_date = datetime.strptime(
                    f'{month} {day} {year}', date_format)
                break
            except ValueError:
                continue
        if parsed_date:
            formatted = parsed_date.strftime('%m/%d/%Y')
            if formatted not in dates:
                dates.append(formatted)
    start = dates[0] if dates else ''
    calendar_year = bool(re.search(r'calendar', raw, re.IGNORECASE))
    if len(dates) >= 2:
        start_date = datetime.strptime(dates[0], '%m/%d/%Y')
        end_date = datetime.strptime(dates[1], '%m/%d/%Y')
        calendar_year = calendar_year or (
            start_date.month == 1 and start_date.day == 1
            and end_date.month == 12 and end_date.day == 31
            and start_date.year == end_date.year)
    return start, calendar_year


# ── waiting periods ────────────────────────────────────────────────────────


def _nj_waiting_months(text):
    """\"6 months\" / \"12 Months\" / \"1 year\" -> number of months, or None."""
    low = str(text or '').lower()
    m = re.search(r'(\d+)\s*(month|year)', low)
    if not m:
        return None
    return int(m.group(1)) * (12 if m.group(2) == 'year' else 1)


def _nj_waiting_rows(eligible_benefits):
    """(category, benefit_class, months) for every row that states a wait."""
    rows = []
    for category in eligible_benefits or []:
        if not isinstance(category, dict):
            continue
        for row in category.get('rows') or []:
            if not isinstance(row, dict):
                continue
            text = _nj_text(row.get('waiting_period'))
            if not text:
                continue
            if re.fullmatch(r'none|no|n/?a|0|-|—|no waiting period', text, re.IGNORECASE):
                rows.append((str(category.get('category') or ''),
                             str(row.get('benefit_class') or ''), 0))
                continue
            months = _nj_waiting_months(text)
            if months is None:
                # A wait is stated, but not in months we can count.
                months = -1
            rows.append((str(category.get('category') or ''),
                         str(row.get('benefit_class') or ''), months))
    return rows


def _nj_eligible_benefit_rows(eligible_benefits):
    """Keep every table column and associate rows with stated CDT codes."""
    rows = []
    for category in eligible_benefits or []:
        if not isinstance(category, dict):
            continue
        category_name = _nj_text(category.get('category'))
        for row in category.get('rows') or []:
            if not isinstance(row, dict):
                continue
            benefit_class = _nj_table_text(row.get('benefit_class'))
            services = str(row.get('services_and_usage') or '').strip()
            codes = {
                code.upper() for code in re.findall(r'\bD\d{4}\b', services, re.IGNORECASE)
            }
            codes.update(
                code for code, mapped_class in _NJ_ELIGIBLE_CLASS_BY_CODE.items()
                if benefit_class.casefold() == mapped_class.casefold()
            )
            rows.append({
                'category': _nj_table_text(category_name),
                'benefit_class': benefit_class,
                'codes': sorted(codes),
                'plan_pays': _nj_table_text(row.get('plan_pays')),
                'deductible': _nj_table_text(row.get('deductible')),
                'waiting_period': _nj_table_text(row.get('waiting_period')),
                'services_and_usage': services,
                'frequency_limit': _nj_frequency(services),
            })
    return rows


def _nj_class_row(code, eligible_rows):
    """The Eligible Benefits row of the class `code` falls under, or None."""
    for benefit_class in _NJ_CLASS_ROWS_BY_CODE.get(code, ()):
        row = next((r for r in eligible_rows
                    if str(r.get('benefit_class') or '').casefold() == benefit_class.casefold()), None)
        if row:
            return row
    return None


def _nj_class_not_covered(row):
    """The class row says the plan does not pay for it ("Not A Covered Benefit")."""
    return bool(row) and not _nj_pct(row.get('plan_pays')) and bool(
        re.search(r'not\s+a\s+covered\s+benefit|not\s+covered', row.get('services_and_usage') or '',
                  re.IGNORECASE))


def _nj_class_frequency(row):
    """The class row's frequency limit ("1X7Years", "4X1Year"), '' where it states none."""
    freq = str((row or {}).get('frequency_limit') or '')
    return freq if re.fullmatch(r'\d+X(?:\d+(?:Year|Month|Day)s?|Lifetime)', freq) else ''


def _nj_class_level(row, raw, network):
    """
    The class row's coverage on the network the crawl ran under: the All
    Networks row of that class where the export has one, else the Eligible
    Benefits row's own % (the network the patient was searched on).
    """
    if not row:
        return ''
    if network in {'ppo', 'premier', 'out_of_network'}:
        for item in raw.get('eligible_benefits_all_networks') or []:
            if (isinstance(item, dict) and str(item.get('benefit_class') or '').strip().casefold()
                    == str(row.get('benefit_class') or '').casefold()):
                return _nj_pct((item.get('networks') or {}).get(network))
        return ''
    return _nj_pct(row.get('plan_pays'))


def _nj_table_deductible_applies(rows, service_type):
    """Derive a preventive/diagnostic deductible answer only from matching rows."""
    codes = (_NJ_PREVENTIVE_CODES if service_type == 'preventive'
             else _NJ_DIAGNOSTIC_CODES)
    class_pattern = (
        r'prevent|prophy|fluoride|sealant'
        if service_type == 'preventive'
        else r'diagnostic|exam|x[\s-]?ray|radiograph'
    )
    answers = []
    for row in rows:
        label = f"{row.get('category', '')} {row.get('benefit_class', '')}"
        if not (codes.intersection(row.get('codes') or [])
                or re.search(class_pattern, label, re.IGNORECASE)):
            continue
        answer = _nj_deductible_applies(row.get('deductible'))
        if answer:
            answers.append(answer)
    if 'Yes' in answers:
        return 'Yes'
    return 'No' if answers and all(answer == 'No' for answer in answers) else ''


def _nj_comprehensive_exam_deductible(rows):
    """Deductible status on the Comprehensive and Periodic Exams row."""
    for row in rows:
        if not isinstance(row, dict):
            continue
        if re.search(
            r'\bcomprehensive\s+and\s+periodic\s+exams?\b',
            str(row.get('benefit_class') or ''),
            re.IGNORECASE,
        ):
            answer = _nj_deductible_applies(row.get('deductible'))
            if answer:
                return answer
    return ''


# ═══════════════════════════════════════════════════════════════════════════════
#  NORMALIZER
# ═══════════════════════════════════════════════════════════════════════════════


def _normalize_dd_nj_portal(raw):
    """
    Translate the Delta Dental NJ export into the established Portal contract.

    No Denticon values are introduced here; every field comes from the export.
    """
    info = raw.get('patient_info') or {}
    as_of = _nj_as_of(raw)

    # ── identity ───────────────────────────────────────────────────────────
    name = _nj_text(info.get('patient_name'))
    subscriber_name = _nj_text(info.get('subscriber_name'))
    dob = _nj_mmddyyyy(info.get('date_of_birth'))
    # Use the portal's stated relationship; without one, do not infer a subscriber.
    relationship = _nj_text(info.get('relationship'))
    is_subscriber = relationship.casefold() in {
        'self', 'subscriber', 'employee', 'member', 'insured',
    }
    if not name:
        name = subscriber_name
    # The patient stated as the subscriber: the name and DOB belong to them.
    if is_subscriber and not subscriber_name:
        subscriber_name = name
    subscriber_dob = dob if is_subscriber else ''

    # ── coverage dates ─────────────────────────────────────────────────────
    start_date = _nj_mmddyyyy(info.get('effective_date'))
    end_date = _nj_mmddyyyy(_blank_present_end_date(info.get('eligible_through')))
    # "Eligible Through: Dec 31, 9999" is the portal's way of saying coverage
    # has no end date, so there is no term date to report (Star, 12/08).
    if end_date.endswith('/9999'):
        end_date = ''
    eligibility = _nj_yes_no(
        'yes' if re.search(r'\beligible\b|\bactive\b', str(info.get('coverage_status') or ''),
                           re.IGNORECASE)
        and not re.search(r'\bnot\b|\binactive\b|\bterminated\b', str(info.get('coverage_status') or ''),
                          re.IGNORECASE)
        else ('no' if info.get('coverage_status') else ''))

    # ── maximum and deductible ─────────────────────────────────────────────
    annual = _nj_annual_max_values(info.get('individual_annual_maximum'))
    ortho_maximum = _nj_annual_max_values(info.get('orthodontic_maximum'))
    # Only a deductible the portal states counts; a header that prints no
    # deductible leaves it unstated rather than $0.
    deductible_ind = _nj_deductible_values(info.get('individual_deductible'))
    deductible_fam = _nj_deductible_values(info.get('family_deductible'))
    ded_total = deductible_ind['total']

    period_start, period_calendar = _nj_benefit_period(
        info.get('service_year') or info.get('benefit_period'))

    # ── per-code benefits ──────────────────────────────────────────────────
    lookup = [r for r in (raw.get('procedure_lookup') or []) if isinstance(r, dict) and r.get('code')]
    eligible_rows = _nj_eligible_benefit_rows(raw.get('eligible_benefits'))
    selected_network_levels = _nj_selected_network_levels(raw)
    selected_network = str(raw.get('selected_network') or '').strip().lower().replace(' ', '_')

    # Pool service dates across codes that share history.
    history_by_code = {}
    for row in lookup:
        code = str(row['code']).upper().strip()
        dates = _nj_dates(row.get('treatment_history'))
        if dates:
            history_by_code.setdefault(code, [])
            for d in dates:
                if d not in history_by_code[code]:
                    history_by_code[code].append(d)

    groups = {}

    def _link(a, b):
        merged = groups.get(a, {a}) | groups.get(b, {b})
        for member in merged:
            groups[member] = merged

    # The Eligible Benefits table can state that the listed procedures share
    # frequency limits. Their treatment dates therefore apply to every code
    # listed in that row, even when the procedure lookup reports only one.
    # Only the list the portal introduces as sharing ("Similar procedures
    # performed impact frequency limitations - D0210,D0330"); another code
    # named elsewhere in the cell shares nothing (PR #90 review, 12/03).
    for row in eligible_rows:
        m = _NJ_SIMILAR_PROCEDURES_RE.search(row.get('services_and_usage') or '')
        if not m:
            continue
        codes = list(dict.fromkeys(
            code.upper() for code in re.findall(r'D\d{4}', m.group(1), re.IGNORECASE)))
        for other in codes[1:]:
            _link(codes[0], other)
    # A limitation or variation that names another code as sharing it.
    for row in lookup:
        code = str(row['code']).upper().strip()
        text = f"{row.get('frequency') or ''} {' '.join(row.get('variations') or [])}"
        for m in re.finditer(
                r'(?:also\s+appl(?:y|ies)\s+to|shared?\s+(?:limit\w*\s+|frequency\s+)?with|'
                r'combined\s+with)\s*:?\s*(D\d{4}(?:\s*(?:,|/|&|and|or)\s*D\d{4})*)',
                text, re.IGNORECASE):
            for other in re.findall(r'D\d{4}', m.group(1), re.IGNORECASE):
                _link(code, other.upper())

    def _history(code):
        codes = sorted(groups.get(code, {code}))
        dates = []
        for c in codes:
            for d in history_by_code.get(c, []):
                if d not in dates:
                    dates.append(d)
        return ', '.join(_nj_sort_dates(dates)) if dates else 'NH'

    # The plan's orthodontic age, where an Orthodontics row of the Eligible
    # Benefits tab states one ("Age limit: None", "Age limit: Age 2 and Over",
    # "Age limit: Thru age 18"); otherwise none. Its wording is kept for Star's
    # Subscriber / Dependent Age Limit? rows.
    ortho_age = ''
    ortho_age_text = ''
    for category in raw.get('eligible_benefits') or []:
        if not isinstance(category, dict):
            continue
        for erow in category.get('rows') or []:
            if not isinstance(erow, dict):
                continue
            label = f"{category.get('category') or ''} {erow.get('benefit_class') or ''}"
            if re.search(r'orthodont', label, re.IGNORECASE):
                usage = str(erow.get('services_and_usage') or '')
                if not ortho_age and re.search(r'\bage', usage, re.IGNORECASE):
                    ortho_age = _nj_ortho_age(usage)
                    ortho_age_text = _nj_text(usage) if ortho_age else ''
    procedures = []
    categories = {}
    for row in lookup:
        code = str(row['code']).upper().strip()

        status = str(row.get('status') or '')
        if status:
            if _NJ_NOT_COVERED_STATUS_RE.search(status):
                procedures.append({
                    'procedure_code': code, 'description': '',
                    'benefit_level': 'Not Covered', 'frequency_limit': 'NC',
                    'age_limit': '', 'late_date_of_service': _history(code),
                    'deductible': '', 'limitation': status,
                    'alternate_benefit': False, 'nj_listed': False,
                })
            else:
                # The code-specific lookup failed: the separately verified
                # selected-network percentage, else the code's class row
                # (coverage and frequency, Star UAT 12/09), can still be stated.
                class_row = _nj_class_row(code, eligible_rows)
                if _nj_class_not_covered(class_row):
                    level, frequency = 'Not Covered', 'NC'
                else:
                    level = (selected_network_levels.get(code)
                             or _nj_class_level(class_row, raw, selected_network))
                    frequency = _nj_class_frequency(class_row) if level else ''
                procedures.append({
                    'procedure_code': code, 'description': '',
                    'benefit_level': level,
                    'frequency_limit': frequency,
                    'age_limit': '', 'late_date_of_service': _history(code),
                    'deductible': '', 'limitation': status,
                    'alternate_benefit': False, 'nj_listed': False,
                    'class_row': (class_row or {}).get('benefit_class', ''),
                })
            continue

        variations = [str(v) for v in (row.get('variations') or []) if _nj_text(v)]
        frequency_text = _nj_text(row.get('frequency'))
        if selected_network in {'ppo', 'premier', 'out_of_network'} and code in _NJ_NETWORK_CLASS_BY_CODE:
            # Never silently compare another network's procedure lookup value
            # when the selected network's All Networks value was not captured.
            level = selected_network_levels.get(code, '')
        else:
            level = _nj_pct(row.get('plan_pays'))
        coverage_type = _nj_text(row.get('coverage_type'))
        # A code the portal prints at 0% (or states "not covered") is one the
        # plan does not pay for.
        not_covered = bool(
            re.search(r'not\s+covered|not\s+a\s+benefit', f'{coverage_type} {frequency_text}',
                      re.IGNORECASE)
            and not level)
        alternate = _nj_alternate_benefit(coverage_type, frequency_text, ' '.join(variations))

        limitation = ' '.join(
            part for part in (frequency_text, ' | '.join(variations)) if part)
        frequency = 'NC' if not_covered else _nj_frequency(frequency_text)
        if not frequency and level:
            # The lookup prints no frequency ("N/A"): the code's class row
            # states it, where it has one (D5212 "Dentures and Partials: 1
            # per 7 Years", Star UAT 12/09).
            frequency = _nj_class_frequency(_nj_class_row(code, eligible_rows))
        procedures.append({
            'procedure_code': code,
            'description': _nj_text(row.get('description')),
            'benefit_level': 'Not Covered' if not_covered else level,
            'frequency_limit': frequency,
            'age_limit': ('' if not_covered else
                          ortho_age if (code in _NJ_ORTHO_CODES and ortho_age) else
                          _nj_age_limit(*variations)),
            'late_date_of_service': _history(code),
            'deductible': _nj_text(row.get('deductible')),
            'limitation': limitation,
            'alternate_benefit': alternate,
            'nj_listed': True,
            'benefit_class': _nj_text(row.get('benefit_class')),
        })

        group = _nj_text(row.get('benefit_class')).upper()
        pct = re.search(r'\d+(?:\.\d+)?', level)
        if group and pct:
            best = categories.setdefault(group, {'in': None})
            value = float(pct.group(0))
            if best['in'] is None or value > best['in']:
                best['in'] = value

    # The All Networks dialog states PPO, Premier and out-of-network coverage
    # per benefit class. Prefer those direct values over the single-network
    # summary table when the extension was able to capture the dialog.
    covered_services = []
    all_network_rows = raw.get('eligible_benefits_all_networks') or []
    if isinstance(all_network_rows, list):
        for row in all_network_rows:
            if not isinstance(row, dict):
                continue
            label = _nj_text(row.get('benefit_class'))
            networks = row.get('networks') or {}
            if not label or not isinstance(networks, dict):
                continue
            covered_services.append({
                'category': label.upper(),
                'in_network': _nj_text(networks.get('ppo')),
                'premier_network': _nj_text(networks.get('premier')),
                'out_of_network': _nj_text(networks.get('out_of_network')),
                'services': label,
            })

    # Older exports, or pages where the dialog was unavailable, have only
    # the eligible-benefits table for the network the patient was searched on.
    if not covered_services:
        for category in raw.get('eligible_benefits') or []:
            if not isinstance(category, dict):
                continue
            best = None
            for row in category.get('rows') or []:
                if not isinstance(row, dict):
                    continue
                m = re.search(r'\d+(?:\.\d+)?', _nj_pct(row.get('plan_pays')))
                if m and (best is None or float(m.group(0)) > best):
                    best = float(m.group(0))
            label = _nj_text(category.get('category'))
            if label:
                covered_services.append({
                    'category': label.upper(),
                    'in_network': '' if best is None else f'{best:g}%',
                    'out_of_network': '',
                    'services': label,
                })
    if not covered_services:
        covered_services = [{
            'category': group,
            'in_network': '' if best['in'] is None else f"{best['in']:g}%",
            'out_of_network': '',
            'services': group.title(),
        } for group, best in categories.items()]

    # ── provisions ─────────────────────────────────────────────────────────
    provisions = []
    if _nj_text(info.get('cob_coverage_type')):
        provisions.append({'rule': 'Coordination of Benefits Rule',
                           'value': _nj_text(info.get('cob_coverage_type'))})
    if period_start:
        kind = 'CALENDAR YEAR' if period_calendar else 'PLAN YEAR'
        provisions.append({'rule': 'Benefit Period',
                           'value': f'{kind} Start Date: {period_start}'})

    waits = _nj_waiting_rows(raw.get('eligible_benefits'))
    exam_deductible = _nj_comprehensive_exam_deductible(eligible_rows)
    if waits and all(months == 0 for _, _, months in waits):
        provisions.append({'rule': 'Waiting Period', 'value': 'No waiting period'})

    by_code = {p['procedure_code']: p for p in procedures}
    plan_type = _nj_text(info.get('plan_type'))
    carrier_name = 'Delta Dental of New Jersey'

    return {
        '_skip_llm': True,
        '_nj': True,
        '_source_insurer': 'delta dental nj',
        # The portal prints no payer ID or claims address.
        'carrier_information': {'name': carrier_name},
        'subscriber_info': {
            'name': subscriber_name,
            'dob': subscriber_dob,
            'relation': relationship,
        },
        'metlife_data': {
            'patient': {'name': name, 'dob': dob, 'relationship': relationship,
                        'eligibility': eligibility},
            'plan_details': {
                'start_date': start_date,
                'end_date': end_date,
                'subscriber_id': _nj_text(info.get('subscriber_number')),
                'employer_group': _nj_text(info.get('group_name')),
                'group_number': _nj_text(info.get('group_number')),
                'network': plan_type,
                'plan_type': plan_type,
            },
            'financials': {
                'annual_max': annual,
                'deductible_ind': deductible_ind,
                'deductible_fam': deductible_fam,
                'ortho_lifetime': {
                    'total': ortho_maximum['total'],
                    'used': ortho_maximum['used'],
                    'remaining': ortho_maximum['remaining'],
                    'category': 'Orthodontics',
                },
            },
            'provider_info': {'provider_name': '', 'provider_network_status': ''},
            'covered_services': covered_services,
            'provisions': provisions,
        },
        'benefit_coverage': {'procedures': procedures},
        '_nj_meta': {
            'scraped_on': as_of.strftime('%m/%d/%Y'),
            'selected_network': _nj_text(raw.get('selected_network')).lower(),
            'benefit_period_start': period_start,
            'benefit_period_calendar': period_calendar,
            'waiting_rows': waits,
            'eligible_benefit_rows': eligible_rows,
            'claim_submit_time_limit_days': _nj_text(info.get('claim_submit_time_limit_days')),
            'dependent_eligibility': _nj_text(info.get('dependent_eligibility')),
            'student_eligibility': _nj_text(info.get('student_eligibility')),
            'ded_applies_preventative': (
                exam_deductible
                or _nj_deductible_applies((by_code.get('D0120') or {}).get('deductible'))
                or _nj_table_deductible_applies(eligible_rows, 'preventive')),
            'ded_applies_diagnostic': (
                exam_deductible
                or _nj_deductible_applies((by_code.get('D0220') or {}).get('deductible'))
                or _nj_table_deductible_applies(eligible_rows, 'diagnostic')),
            'missing_tooth_clause': _nj_missing_tooth_clause(
                *(raw.get('procedure_notes') or [])),
            # The header states a deductible of $0 (or none at all).
            'deductible_stated': bool(ded_total),
            'deductible_zero': bool(ded_total) and _nj_amount(ded_total) == 0,
            'procedure_count': len(procedures),
            # Every code the extension looked up, and the ones the portal
            # answered with nothing to read (not found / invalid / out-of-state
            # provider). A code that is simply "not covered" is an answer, not
            # a gap, so it is left out of `unread_codes`.
            'requested_codes': [p['procedure_code'] for p in procedures],
            'unread_codes': [
                p['procedure_code'] for p in procedures
                if (not p.get('nj_listed')
                    and not _nj_pct(p.get('benefit_level'))
                    and p.get('benefit_level') != 'Not Covered')],
            'ortho_age': ortho_age,
            'ortho_age_text': ortho_age_text,
        },
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  OUTPUT RULES
# ═══════════════════════════════════════════════════════════════════════════════


def _apply_dd_nj_output_rules(data, normalized):
    """
    Delta Dental NJ answers the portal states, put over the shared extraction
    (Star Dental). Only stated values: what the portal leaves out stays not
    stated, as on Star's DD RI.

    The sheet's Preventative / Basic / Major rows name procedure codes (D0120,
    D2160, D2740), and the portal states an exact percentage per code, so the
    per-code value is used rather than the shared category reading.
    """
    procedures = {
        str(p.get('procedure_code', '')).upper(): p
        for p in ((normalized.get('benefit_coverage') or {}).get('procedures') or [])
    }

    def _level(*codes):
        for code in codes:
            level = str((procedures.get(code) or {}).get('benefit_level') or '').strip()
            if level:
                return level
        return ''

    for key, codes in (
        ('pct_prev', ('D0120', 'D1110', 'D0150')),
        ('pct_basic', ('D2160', 'D2140', 'D2331', 'D2391')),
        ('pct_major', ('D2740', 'D6750', 'D5110')),
    ):
        level = _level(*codes)
        if level:
            data[key] = '0%' if level == 'Not Covered' else level

    def _covered(code):
        """Three-valued: covered, not covered, or never stated."""
        record = procedures.get(code)
        if record is None or not str(record.get('benefit_level') or '').strip():
            return None
        m = re.search(r'(\d+(?:\.\d+)?)\s*%', str(record['benefit_level']))
        return bool(m) and float(m.group(1)) > 0

    def _paid_as_itself(code):
        if (procedures.get(code) or {}).get('alternate_benefit'):
            return False
        return _covered(code)

    # The portal has no Alternate Benefits provision; the downgrade questions
    # are answered through the codes. A posterior composite is downgraded where
    # the portal states an alternate (amalgam) benefit against D2391, and not
    # where the amalgam and the composite are each paid as themselves. A
    # composite simply not covered says nothing of a downgrade (Smile reads
    # that as Yes).
    amalgam, composite = _paid_as_itself('D2160'), _paid_as_itself('D2391')
    if (procedures.get('D2391') or {}).get('alternate_benefit'):
        data['posterior_composite_downgrade'] = 'Yes'
    elif amalgam and composite:
        data['posterior_composite_downgrade'] = 'No'
    else:
        data['posterior_composite_downgrade'] = '—'

    # A posterior crown is not downgraded where major services are paid for and
    # the portal states no alternate benefit against it; where it does, it is.
    if _covered('D2740') is True:
        data['porcelain_posterior_downgrade'] = (
            'Yes' if (procedures.get('D2740') or {}).get('alternate_benefit') else 'No')

    meta = normalized.get('_nj_meta') or {}

    # Whether the deductible comes out of preventive and diagnostic work is
    # stated on the D0120 and D0220 cards.
    for key, source in (('ded_prev', 'ded_applies_preventative'),
                        ('ded_diag', 'ded_applies_diagnostic')):
        answer = meta.get(source)
        if answer:
            data[key] = answer
    # A plan whose deductible is $0 takes none out of anything.
    if meta.get('deductible_zero'):
        data['ded_prev'] = 'No'
        data['ded_diag'] = 'No'

    missing = meta.get('missing_tooth_clause')
    if missing in ('Yes', 'No'):
        data['missing_tooth'] = missing

    # Only the deductibles and maximums the header lists: no family deductible
    # derived from the individual one (Smile's 3x), no orthodontic deductible
    # (the portal lists none), and an amount used the header does not state is
    # unknown, not $0 met.
    financials = ((normalized.get('metlife_data') or {}).get('financials') or {})
    for key, record in (('indiv_ded_paid', 'deductible_ind'), ('family_ded_paid', 'deductible_fam'),
                        ('yearly_max_paid', 'annual_max')):
        if not str((financials.get(record) or {}).get('used') or '').strip():
            data[key] = '\u2014'
    if not str((financials.get('deductible_ind') or {}).get('total') or '').strip():
        data['indiv_ded'] = '\u2014'
    if not str((financials.get('deductible_fam') or {}).get('total') or '').strip():
        data['family_ded'] = '\u2014'
        data['family_ded_paid'] = '\u2014'
    data['ortho_ded'] = '\u2014'
    data['ortho_ded_paid'] = '\u2014'
    if not str((financials.get('ortho_lifetime') or {}).get('total') or '').strip():
        data['ortho_max'] = '\u2014'
        data['ortho_max_paid'] = '\u2014'

    # Waiting periods come from the Eligible Benefits tab, one row per class.
    waits = meta.get('waiting_rows') or []
    if waits:
        outstanding = [w for w in waits if w[2] != 0]
        data['waiting_period'] = 'Yes' if outstanding else 'No'
        if outstanding:
            counted = [w[2] for w in outstanding if w[2] > 0]
            data['waiting_period_mo'] = str(max(counted)) if counted else '\u2014'
            applies = []
            for category, _benefit_class, _months in outstanding:
                if category and category not in applies:
                    applies.append(category)
            if applies:
                data['applies_to'] = (', '.join(applies) if len(applies) <= 3 else
                                      ', '.join(applies[:3]) + f' +{len(applies) - 3} more')
        else:
            data['waiting_period_mo'] = '0'

    # The portal prints a date of birth for the member being read only. The
    # shared extraction would give a dependent's subscriber the dependent's own.
    subscriber = normalized.get('subscriber_info') or {}
    if not str(subscriber.get('dob') or '').strip():
        data['subscriber_dob'] = '\u2014'

    # D4341's quadrants per day are read by the carrier from the Eligible
    # Benefits row that states them ("2 quads allowed per day"); the code's own
    # description ("Four Or More Teeth Per Quadrant") is not a count of them,
    # and the portal states no "preventive in yearly max" either.
    data['d4341_number_of_quads'] = '—'
    data['prev_in_max'] = '—'
    return data