"""SEC EDGAR companyfacts: public XBRL ground truth for real filings.

Fetches a company's full XBRL fact history from the SEC's free API and
extracts annual (10-K) values with full provenance: the concept tag used,
the accession number, the period, and the filing date ride with every
number. Tag-normalization fallback chains handle the real-world mess where
two companies report the same economic concept under different tags.

SEC asks API users to identify themselves: set SEC_EDGAR_USER_AGENT to
"your-project (your-contact@example.com)" in the environment.
"""

import html
import json
import os
import re
import urllib.request
from pathlib import Path

BASE = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
FILING_BASE = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}"


def user_agent() -> str:
    ua = os.environ.get("SEC_EDGAR_USER_AGENT")
    if not ua:
        raise RuntimeError(
            "Set SEC_EDGAR_USER_AGENT (e.g. 'my-project (me@example.com)'); "
            "the SEC requires API callers to identify themselves"
        )
    return ua


def fetch_company_facts(cik: int) -> dict:
    """Download the full companyfacts JSON for one company (network)."""
    req = urllib.request.Request(BASE.format(cik=cik),
                                 headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def load_or_fetch(cik: int, cache_path: Path) -> dict:
    """Offline-first: use the cached snapshot if present, else fetch and
    cache. Notebooks bundle their snapshots so re-runs need no network."""
    cache_path = Path(cache_path)
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))
    facts = fetch_company_facts(cik)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(facts), encoding="utf-8")
    return facts


def annual_value(facts: dict, concept: str, fiscal_year: int,
                 unit: str = "USD") -> dict:
    """The 10-K value for one concept and fiscal year, with provenance.

    Instant concepts (balance-sheet): the latest period end for that fy.
    Duration concepts (income-statement): the LONGEST period for that fy;
    a 10-K also carries quarterly durations, which must not win.
    """
    try:
        entries = facts["facts"]["us-gaap"][concept]["units"][unit]
    except KeyError:
        raise KeyError(f"concept {concept!r} (unit {unit}) not in facts")
    candidates = [e for e in entries
                  if e.get("form") == "10-K" and e.get("fy") == fiscal_year
                  and e.get("fp") == "FY"]
    if not candidates:
        raise KeyError(f"{concept}: no 10-K entry for FY{fiscal_year}")

    def span(e):
        if "start" not in e:
            return 0
        y1, m1, d1 = map(int, e["start"].split("-"))
        y2, m2, d2 = map(int, e["end"].split("-"))
        return (y2 - y1) * 372 + (m2 - m1) * 31 + (d2 - d1)

    best = max(candidates, key=lambda e: (span(e), e["end"], e.get("filed", "")))
    return {
        "value": best["val"],
        "concept": concept,
        "unit": unit,
        "fiscal_year": fiscal_year,
        "period_end": best["end"],
        "accession": best.get("accn"),
        "filed": best.get("filed"),
    }


def first_available(facts: dict, concepts: list[str], fiscal_year: int,
                    unit: str = "USD") -> dict:
    """Tag normalization: try concepts in order, return the first that
    exists for this filer/year. Provenance records WHICH tag matched;
    two companies may report the same economics under different tags."""
    errors = []
    for concept in concepts:
        try:
            return annual_value(facts, concept, fiscal_year, unit)
        except KeyError as e:
            errors.append(str(e))
    raise KeyError(f"none of {concepts} available for FY{fiscal_year}: {errors}")


def trim_facts(facts: dict, concepts: list[str]) -> dict:
    """A small snapshot holding only the named concepts, bundleable in a
    repo so notebooks and tests replay offline against real filed data."""
    gaap = facts["facts"]["us-gaap"]
    return {
        "entityName": facts.get("entityName"),
        "cik": facts.get("cik"),
        "facts": {"us-gaap": {c: gaap[c] for c in concepts if c in gaap}},
    }


# --------------------------------------------------------- dimensional facts
#
# The companyfacts API above returns only TOTAL-company annual values; it
# has no notion of dimensions (segments, geographies, product lines). Those
# live in the filing itself, in the SEC's own HTML rendering of the XBRL
# ("R-files": one per financial statement or footnote, indexed by
# FilingSummary.xml). The functions below fetch and parse that rendering
# generically; they know nothing about segments specifically, only that
# R-files are tables whose row headers ('rh' rows) mark a dimensional
# member and whose data rows carry a concept tag (readable off the page's
# own 'defref_...' links, the same mechanism the SEC's own viewer uses).


def _strip_tags(fragment: str) -> str:
    """Plain text of one HTML fragment: no parser dependency needed, since the
    R-file markup is simple and regular enough for a tag-strip + unescape."""
    text = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _concept_colon(raw: str) -> str:
    """'us-gaap_Revenues' -> 'us-gaap:Revenues'; a dimensional pair
    'us-gaap_StatementBusinessSegmentsAxis=pg_BeautySegmentMember' has the
    prefix/local-name underscore on BOTH sides of the '=', so each side
    gets its own (first-underscore-only) substitution."""
    return "=".join(part.replace("_", ":", 1) for part in raw.split("="))


def fetch_filing_summary(cik: int, accession: str) -> str:
    """FilingSummary.xml for one accession: the index of every R-file
    (rendered financial statement / footnote table) the filing contains,
    with a ShortName describing each."""
    accn = accession.replace("-", "")
    url = f"{FILING_BASE.format(cik=cik, accession=accn)}/FilingSummary.xml"
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def find_report(filing_summary_xml: str, short_name_contains: str) -> dict:
    """Locate one R-file by a case-insensitive substring of its ShortName.
    Dimensional disclosures (segments, geography, product lines...) each
    get their own R-file; this is how a notebook finds the right one
    without guessing its number."""
    needle = short_name_contains.lower()
    for block in re.findall(r"<Report[^>]*>.*?</Report>", filing_summary_xml, re.S):
        m = re.search(r"<ShortName>(.*?)</ShortName>", block, re.S)
        if m and needle in html.unescape(m.group(1)).lower():
            html_file = re.search(r"<HtmlFileName>(.*?)</HtmlFileName>", block)
            long_name = re.search(r"<LongName>(.*?)</LongName>", block, re.S)
            return {
                "short_name": html.unescape(m.group(1)).strip(),
                "long_name": html.unescape(long_name.group(1)).strip() if long_name else None,
                "html_file": html_file.group(1).strip() if html_file else None,
            }
    raise KeyError(f"no report with ShortName containing {short_name_contains!r}")


def fetch_r_file(cik: int, accession: str, html_file: str) -> str:
    """One rendered R-file: the SEC's HTML table for one footnote or
    statement, dimensional facts included."""
    accn = accession.replace("-", "")
    url = f"{FILING_BASE.format(cik=cik, accession=accn)}/{html_file}"
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def parse_report_table(r_file_html: str) -> dict:
    """One R-file's headers (period labels) and rows. Each row carries its
    rendered label, the XBRL concept tag it was built from, and its
    values across every period column. A row's concept tag is read off
    the same 'defref_...' link the SEC's own viewer uses to show XBRL
    detail on click; for a dimensional row header this doubles as
    'axis=member' (e.g. 'us-gaap:StatementBusinessSegmentsAxis=pg:BeautySegmentMember')."""
    head = re.search(r'<table class="report".*?</tr>\s*<tr>(.*?)</tr>', r_file_html, re.S)
    headers = ([_strip_tags(t) for t in re.findall(r'<th class="th">(.*?)</th>', head.group(1), re.S)]
               if head else [])

    rows = []
    for m in re.finditer(r'<tr class="(r[a-z]+)">(.*?)</tr>', r_file_html, re.S):
        row_class, block = m.group(1), m.group(2)
        onclick = re.search(r"showAR\( this, '([^']*)'", block)
        concept = _concept_colon(onclick.group(1).replace("defref_", "")) if onclick else None
        label_m = re.search(r'<td class="pl"[^>]*>(.*?)</td>', block, re.S)
        label = _strip_tags(label_m.group(1)) if label_m else _strip_tags(block)
        values = [_strip_tags(v) for v in
                  re.findall(r'<td class="(?:nump|num|text)"[^>]*>(.*?)</td>', block, re.S)]
        rows.append({"row_class": row_class, "label": label, "concept": concept, "values": values})
    return {"headers": headers, "rows": rows}


def group_report_rows(table: dict) -> list[dict]:
    """Split a parsed R-file's flat row list into dimensional groups. A
    'rh' (row header) row marks a new dimensional member: a segment, a
    geography, whatever axis the filer used; every data row after it
    belongs to that group until the next 'rh' row. Rows before the first
    'rh' row belong to the filer's consolidated total. This is generic:
    it knows nothing about segments specifically, only how the SEC
    renders any dimensional breakdown."""
    groups = []
    current = {"label": "Total (consolidated)", "axis": None, "member": None, "rows": []}
    for row in table["rows"]:
        if row["row_class"] == "rh":
            groups.append(current)
            axis, _, member = (row["concept"] or "").partition("=")
            current = {"label": row["label"], "axis": axis or None, "member": member or None, "rows": []}
        elif row["label"] != "Segment Reporting Information [Line Items]":
            current["rows"].append(row)
    groups.append(current)
    return groups


def report_value(row: dict, headers: list[str], period_label: str):
    """The numeric value of one parsed row at one period column, honoring
    parenthesized negatives and blank cells (returns None for a blank)."""
    if period_label not in headers:
        raise KeyError(f"{period_label!r} not in report headers {headers}")
    raw = row["values"][headers.index(period_label)]
    if not raw or raw.strip() in ("", "-"):
        return None
    digits = re.sub(r"[^0-9.]", "", raw)
    if not digits:
        return None
    value = float(digits)
    return -value if raw.strip().startswith("(") else value


def load_or_fetch_segment_groups(cik: int, accession: str, filed: str, cache_path: Path,
                                 short_name_contains: str, period_label: str) -> dict:
    """Offline-first, same pattern as load_or_fetch: the cached dimensional
    snapshot if present, else fetch the filing's R-files, locate the
    right table by its ShortName, parse + group it, cache, and return.
    Every figure in the result carries its concept tag; the snapshot as a
    whole carries the accession, filed date, and which R-file it came from."""
    cache_path = Path(cache_path)
    if cache_path.exists():
        return json.loads(cache_path.read_text(encoding="utf-8"))

    summary = fetch_filing_summary(cik, accession)
    report = find_report(summary, short_name_contains)
    r_html = fetch_r_file(cik, accession, report["html_file"])
    table = parse_report_table(r_html)
    groups = group_report_rows(table)

    snapshot = {
        "cik": cik,
        "accession": accession,
        "filed": filed,
        "r_file": report["html_file"],
        "short_name": report["short_name"],
        "unit": "USD",
        "headers": table["headers"],
        "period_label": period_label,
        "groups": [
            {
                "label": g["label"],
                "axis": g["axis"],
                "member": g["member"],
                "figures": {r["label"]: report_value(r, table["headers"], period_label) for r in g["rows"]},
                "concepts": {r["label"]: r["concept"] for r in g["rows"]},
            }
            for g in groups
        ],
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    return snapshot


# Fallback chains for the concepts the ratio panel needs. Order matters:
# most-specific modern tag first.
REVENUE = ["RevenueFromContractWithCustomerExcludingAssessedTax",
           "Revenues", "SalesRevenueNet"]
EQUITY = ["StockholdersEquity",
          "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"]
# For the accounting equation A = L + E, equity must INCLUDE noncontrolling
# interests; parent-only equity (EQUITY chain) is the ROE denominator.
TOTAL_EQUITY = ["StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
                "StockholdersEquity"]
COGS = ["CostOfGoodsAndServicesSold", "CostOfRevenue", "CostOfGoodsSold"]
