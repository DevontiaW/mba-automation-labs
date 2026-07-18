"""Tests for accounting_primitives.edgar: run entirely offline against
trimmed snapshots of REAL filed XBRL data (P&G and Colgate 10-Ks)."""

import json
from pathlib import Path

import pytest

from accounting_primitives.edgar import (
    COGS,
    EQUITY,
    REVENUE,
    TOTAL_EQUITY,
    annual_value,
    find_report,
    first_available,
    group_report_rows,
    load_or_fetch_segment_groups,
    parse_report_table,
    report_value,
    trim_facts,
)

FIXTURES = Path(__file__).parent / "fixtures"
PG = json.loads((FIXTURES / "PG_facts.json").read_text(encoding="utf-8"))
CL = json.loads((FIXTURES / "CL_facts.json").read_text(encoding="utf-8"))

# A minimal stand-in for one SEC R-file: two periods, a consolidated total,
# and one dimensional segment ('rh' row): small enough to hand-verify,
# structurally identical to the real filings' rendering.
MINI_R_FILE = """
<html><body>
<span style="display: none;">v3.25.2</span>
<table class="report" border="0" cellspacing="2" id="id1">
<tr><th class="tl" colspan="1" rowspan="2"><div><strong>SEGMENT INFO - USD ($) $ in Millions</strong></div></th>
<th class="th" colspan="2">12 Months Ended</th></tr>
<tr><th class="th"><div>Jun. 30, 2025</div></th><th class="th"><div>Jun. 30, 2024</div></th></tr>
<tr class="ro"><td class="pl" valign="top"><a class="a" href="javascript:void(0);" onclick="Show.showAR( this, 'defref_us-gaap_Revenues', window );">Net sales</a></td>
<td class="nump">$ 100<span></span></td><td class="nump">$ 90<span></span></td></tr>
<tr class="rh"><td class="pl" valign="top"><a class="a" href="javascript:void(0);" onclick="Show.showAR( this, 'defref_us-gaap_StatementBusinessSegmentsAxis=ex_WidgetsSegmentMember', window );"><strong>Widgets | Operating Segments</strong></a></td>
<td class="text">&#160;</td><td class="text">&#160;</td></tr>
<tr class="ro"><td class="pl" valign="top"><a class="a" href="javascript:void(0);" onclick="Show.showAR( this, 'defref_us-gaap_Revenues', window );">Net sales</a></td>
<td class="nump">60<span></span></td><td class="nump">55<span></span></td></tr>
<tr class="re"><td class="pl" valign="top"><a class="a" href="javascript:void(0);" onclick="Show.showAR( this, 'defref_us-gaap_OperatingIncomeLoss', window );">Operating profit</a></td>
<td class="num">(5)<span></span></td><td class="num">3<span></span></td></tr>
</table>
</body></html>
"""

MINI_FILING_SUMMARY = """<?xml version="1.0"?>
<FilingSummary>
<Reports>
<Report><ShortName>SEGMENT INFORMATION</ShortName><LongName>Note X</LongName><HtmlFileName>R9.htm</HtmlFileName></Report>
<Report><ShortName>COVER PAGE</ShortName><LongName>Cover</LongName><HtmlFileName>R1.htm</HtmlFileName></Report>
</Reports>
</FilingSummary>
"""


class TestAnnualValue:
    def test_instant_concept_picks_fiscal_year_end(self):
        # A FY2025 10-K also carries the PRIOR year's balance sheet;
        # annual_value must return the 2025-06-30 figure, not 2024-06-30.
        a = annual_value(PG, "Assets", 2025)
        assert a["period_end"] == "2025-06-30"
        assert a["value"] > 0

    def test_duration_concept_picks_full_year_not_quarter(self):
        r = annual_value(PG, "Revenues", 2025)
        assert r["value"] > 50_000_000_000  # a full P&G year, not a quarter

    def test_provenance_travels(self):
        a = annual_value(CL, "Assets", 2025)
        assert a["accession"] and a["filed"] and a["period_end"] == "2025-12-31"

    def test_missing_year_raises(self):
        with pytest.raises(KeyError, match="FY1999"):
            annual_value(PG, "Assets", 1999)

    def test_missing_concept_raises(self):
        with pytest.raises(KeyError, match="not in facts"):
            annual_value(PG, "WarpDriveAmortization", 2025)


class TestTagNormalization:
    def test_same_economics_different_tags(self):
        # P&G reports revenue as 'Revenues'; Colgate uses the ASC-606 tag.
        pg = first_available(PG, REVENUE, 2025)
        cl = first_available(CL, REVENUE, 2025)
        assert pg["concept"] == "Revenues"
        assert cl["concept"] == "RevenueFromContractWithCustomerExcludingAssessedTax"

    def test_equity_fallback(self):
        pg = first_available(PG, EQUITY, 2025)
        cl = first_available(CL, EQUITY, 2025)
        assert cl["concept"] == "StockholdersEquity"
        assert pg["concept"] != "StockholdersEquity"  # P&G needs the fallback

    def test_cogs_fallback(self):
        assert first_available(PG, COGS, 2025)["concept"] == "CostOfGoodsAndServicesSold"
        assert first_available(CL, COGS, 2025)["concept"] == "CostOfRevenue"

    def test_exhausted_chain_raises(self):
        with pytest.raises(KeyError, match="none of"):
            first_available(PG, ["NoSuchTag", "AlsoMissing"], 2025)


class TestStructuralSanity:
    def test_accounting_equation_holds_in_the_filing(self):
        # A = L + E requires TOTAL equity (incl. noncontrolling interests).
        for facts in (PG, CL):
            a = annual_value(facts, "Assets", 2025)["value"]
            l = annual_value(facts, "Liabilities", 2025)["value"]
            e = first_available(facts, TOTAL_EQUITY, 2025)["value"]
            assert a == pytest.approx(l + e, rel=1e-3)

    def test_parent_vs_total_equity_is_a_real_gap(self):
        # Colgate's parent book equity is tiny (buyback-driven treasury
        # stock); the NCI gap breaks A = L + parent-equity. This is the
        # wrinkle A01 teaches; the test pins it to the real filing.
        parent = first_available(CL, EQUITY, 2025)["value"]
        total = first_available(CL, TOTAL_EQUITY, 2025)["value"]
        assert parent < total  # NCI is real money at Colgate

    def test_fiscal_year_ends_differ(self):
        # The comparability caveat the A01 notebook flags: same FY label,
        # six months apart.
        pg_end = annual_value(PG, "Assets", 2025)["period_end"]
        cl_end = annual_value(CL, "Assets", 2025)["period_end"]
        assert pg_end[5:7] == "06" and cl_end[5:7] == "12"

    def test_trim_roundtrip(self):
        t = trim_facts(PG, ["Assets"])
        assert list(t["facts"]["us-gaap"]) == ["Assets"]
        assert annual_value(t, "Assets", 2025)["value"] == annual_value(PG, "Assets", 2025)["value"]


class TestDimensionalReportParsing:
    """The companyfacts API has no dimensions (no segment axis); segment
    data has to come from the filing's own rendered R-files instead. These
    tests run against a small hand-built stand-in, not a live filing."""

    def test_find_report_by_short_name(self):
        report = find_report(MINI_FILING_SUMMARY, "segment")
        assert report == {"short_name": "SEGMENT INFORMATION", "long_name": "Note X",
                          "html_file": "R9.htm"}

    def test_find_report_missing_raises(self):
        with pytest.raises(KeyError, match="no report"):
            find_report(MINI_FILING_SUMMARY, "nonexistent disclosure")

    def test_parse_report_table_headers_and_rows(self):
        table = parse_report_table(MINI_R_FILE)
        assert table["headers"] == ["Jun. 30, 2025", "Jun. 30, 2024"]
        assert len(table["rows"]) == 4
        assert table["rows"][0]["label"] == "Net sales"
        assert table["rows"][0]["concept"] == "us-gaap:Revenues"

    def test_dimensional_row_concept_is_axis_equals_member(self):
        table = parse_report_table(MINI_R_FILE)
        header_row = next(r for r in table["rows"] if r["row_class"] == "rh")
        assert header_row["concept"] == "us-gaap:StatementBusinessSegmentsAxis=ex:WidgetsSegmentMember"

    def test_report_value_handles_parenthesized_negative(self):
        table = parse_report_table(MINI_R_FILE)
        profit_row = next(r for r in table["rows"] if r["label"] == "Operating profit")
        assert report_value(profit_row, table["headers"], "Jun. 30, 2025") == -5.0
        assert report_value(profit_row, table["headers"], "Jun. 30, 2024") == 3.0

    def test_group_report_rows_splits_on_segment_header(self):
        table = parse_report_table(MINI_R_FILE)
        groups = group_report_rows(table)
        labels = [g["label"] for g in groups]
        assert labels == ["Total (consolidated)", "Widgets | Operating Segments"]
        total, widgets = groups
        assert len(total["rows"]) == 1  # just the consolidated Net sales row
        assert len(widgets["rows"]) == 2  # Net sales + Operating profit
        assert widgets["axis"] == "us-gaap:StatementBusinessSegmentsAxis"
        assert widgets["member"] == "ex:WidgetsSegmentMember"


class TestSegmentSnapshotCache:
    """The real, bundled snapshots (same offline-first pattern as
    load_or_fetch): a cache hit never touches the network."""

    def test_pg_segment_snapshot_cache_hit(self):
        snap = load_or_fetch_segment_groups(
            cik=80424, accession="0000080424-25-000076", filed="2025-08-04",
            cache_path=FIXTURES / "PG_segments.json",
            short_name_contains="Segment Results", period_label="Jun. 30, 2025",
        )
        labels = [g["label"] for g in snap["groups"]]
        assert "Beauty | Operating Segments" in labels
        beauty = next(g for g in snap["groups"] if g["label"] == "Beauty | Operating Segments")
        assert beauty["figures"]["Net sales"] == 14964.0
        assert beauty["concepts"]["Net sales"] == "us-gaap:Revenues"
        assert snap["accession"] == "0000080424-25-000076"

    def test_cl_segment_snapshot_cache_hit(self):
        snap = load_or_fetch_segment_groups(
            cik=21665, accession="0000021665-26-000006", filed="2026-02-23",
            cache_path=FIXTURES / "CL_segments.json",
            short_name_contains="Net Sales and Operating Profit by Segment",
            period_label="Dec. 31, 2025",
        )
        pet = next(g for g in snap["groups"] if g["label"] == "Operating Segments | Pet Nutrition")
        assert pet["figures"]["Net sales"] == 4613.0
        assert pet["figures"]["Operating profit"] == 1064.0
        assert pet["concepts"]["Operating profit"] == "us-gaap:OperatingIncomeLoss"

    def test_segment_totals_reconcile_to_consolidated(self):
        # Real-data sanity check: segments + unallocated Corporate should
        # sum back to the consolidated total, within filing-rounding.
        pg = json.loads((FIXTURES / "PG_segments.json").read_text(encoding="utf-8"))
        by_label = {g["label"]: g for g in pg["groups"]}
        segment_labels = ["Beauty | Operating Segments", "Grooming | Operating Segments",
                          "Health Care | Operating Segments", "Fabric & Home Care | Operating Segments",
                          "Baby, Feminine & Family Care | Operating Segments"]
        total_sales = sum(by_label[l]["figures"]["Net sales"] for l in segment_labels)
        total_sales += by_label["Corporate"]["figures"]["Net sales"]
        assert total_sales == pytest.approx(by_label["Total (consolidated)"]["figures"]["Net sales"], rel=1e-3)
