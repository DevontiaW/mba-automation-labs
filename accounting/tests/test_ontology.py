"""Tests for accounting_primitives.ontology: the context graph, and the
loader that builds it from REAL segment snapshots (bundled in
tests/fixtures/, same offline-first pattern as test_edgar.py)."""

import json
from pathlib import Path

import pytest

from accounting_primitives.ontology import (
    Company,
    ContextGraph,
    Edge,
    Exposure,
    Segment,
    load_segments_from_snapshot,
)

FIXTURES = Path(__file__).parent / "fixtures"
PG_SNAPSHOT = json.loads((FIXTURES / "PG_segments.json").read_text(encoding="utf-8"))
CL_SNAPSHOT = json.loads((FIXTURES / "CL_segments.json").read_text(encoding="utf-8"))

PG_SEGMENT_MAP = {
    "Beauty | Operating Segments": "Beauty",
    "Grooming | Operating Segments": "Grooming",
    "Health Care | Operating Segments": "Health Care",
    "Fabric & Home Care | Operating Segments": "Fabric & Home Care",
    "Baby, Feminine & Family Care | Operating Segments": "Baby, Feminine & Family Care",
}
CL_SEGMENT_MAP = {
    "Operating Segments | Total Oral, Personal and Home Care | North America": "North America",
    "Operating Segments | Total Oral, Personal and Home Care | Latin America": "Latin America",
    "Operating Segments | Total Oral, Personal and Home Care | Europe": "Europe",
    "Operating Segments | Total Oral, Personal and Home Care | Asia Pacific": "Asia Pacific",
    "Operating Segments | Total Oral, Personal and Home Care | Africa/Eurasia": "Africa/Eurasia",
    "Operating Segments | Pet Nutrition": "Pet Nutrition",
    "Operating Segments | Total Oral, Personal and Home Care":
        ("Oral, Personal & Home Care (aggregate)", False),
}


def load_pg():
    return load_segments_from_snapshot(
        PG_SNAPSHOT, ticker="PG", name="Procter & Gamble", fiscal_year=2025,
        fiscal_year_end="06-30", segment_map=PG_SEGMENT_MAP,
        revenue_key="Net sales", profit_key="EARNINGS BEFORE INCOME TAXES",
    )


def load_cl():
    return load_segments_from_snapshot(
        CL_SNAPSHOT, ticker="CL", name="Colgate-Palmolive", fiscal_year=2025,
        fiscal_year_end="12-31", segment_map=CL_SEGMENT_MAP,
        revenue_key="Net sales", profit_key="Operating profit",
    )


def build_graph():
    pg_company, pg_segments = load_pg()
    cl_company, cl_segments = load_cl()
    g = ContextGraph()
    g.add_company(pg_company)
    g.add_company(cl_company)
    for s in pg_segments + cl_segments:
        g.add_segment(s)
    g.add_exposure(Exposure("pet-nutrition", "Pet food and nutrition products"))
    g.add_exposure(Exposure("grooming-razors", "Razors, blades, shaving/grooming appliances"))
    cl_ophc = g.segments["segment:CL:Oral, Personal & Home Care (aggregate)"]
    g.add_edge("COMPETES_WITH", "segment:PG:Health Care", cl_ophc.id, evidence="Oral Care overlap")
    g.add_edge("COMPETES_WITH", "segment:PG:Fabric & Home Care", cl_ophc.id, evidence="Home Care overlap")
    g.add_edge("EXPOSED_TO", "segment:PG:Grooming", "exposure:grooming-razors", evidence="PG seg. note")
    g.add_edge("EXPOSED_TO", "segment:CL:Pet Nutrition", "exposure:pet-nutrition", evidence="CL seg. note")
    return g


class TestTypes:
    def test_company_id(self):
        c = Company(ticker="PG", name="Procter & Gamble", cik=80424,
                    fiscal_year=2025, fiscal_year_end="06-30")
        assert c.id == "company:PG"

    def test_segment_id_and_margin(self):
        s = Segment(company="PG", name="Beauty", net_sales=14964.0, profit=3454.0,
                    profit_label="EARNINGS BEFORE INCOME TAXES", revenue_concept="us-gaap:Revenues",
                    profit_concept="us-gaap:IncomeLossIncludingPortionAttributableToNoncontrollingInterest",
                    axis="us-gaap:StatementBusinessSegmentsAxis", member="pg:BeautySegmentMember",
                    accession="0000080424-25-000076", filed="2025-08-04")
        assert s.id == "segment:PG:Beauty"
        assert s.margin == pytest.approx(3454.0 / 14964.0)

    def test_segment_zero_sales_margin_raises(self):
        s = Segment(company="X", name="Empty", net_sales=0.0, profit=0.0,
                    profit_label="p", revenue_concept="c", profit_concept="c",
                    axis=None, member=None, accession="a", filed="f")
        with pytest.raises(ValueError, match="margin undefined"):
            s.margin

    def test_exposure_id(self):
        assert Exposure("pet-nutrition", "desc").id == "exposure:pet-nutrition"

    def test_bad_edge_kind_rejected(self):
        g = ContextGraph()
        g.add_company(Company("PG", "Procter & Gamble", 80424, 2025, "06-30"))
        with pytest.raises(ValueError, match="unknown edge kind"):
            g.add_edge("RUMORED_TO_COMPETE_WITH", "company:PG", "company:PG")


class TestSnapshotLoader:
    def test_loads_real_pg_segments(self):
        company, segments = load_pg()
        assert company.id == "company:PG"
        assert company.fiscal_year_end == "06-30"
        names = {s.name for s in segments}
        assert names == {"Beauty", "Grooming", "Health Care", "Fabric & Home Care",
                         "Baby, Feminine & Family Care"}
        beauty = next(s for s in segments if s.name == "Beauty")
        assert beauty.net_sales == 14964.0
        assert beauty.profit == 3454.0
        assert beauty.revenue_concept == "us-gaap:Revenues"
        assert beauty.accession == "0000080424-25-000076"
        assert beauty.filed == "2025-08-04"
        assert beauty.is_reportable is True

    def test_loads_real_cl_segments_including_non_reportable_rollup(self):
        company, segments = load_cl()
        assert company.fiscal_year_end == "12-31"
        by_name = {s.name: s for s in segments}
        assert by_name["Pet Nutrition"].net_sales == 4613.0
        assert by_name["Pet Nutrition"].profit == 1064.0
        rollup = by_name["Oral, Personal & Home Care (aggregate)"]
        assert rollup.is_reportable is False
        assert rollup.net_sales == 15769.0
        # the 6 true reportable segments' net sales sum exactly to the
        # consolidated total (Corporate carries no net sales at Colgate)
        reportable = [s for s in segments if s.is_reportable]
        assert len(reportable) == 6
        assert sum(s.net_sales for s in reportable) == pytest.approx(20382.0, rel=1e-6)

    def test_missing_group_raises(self):
        with pytest.raises(KeyError, match="no group"):
            load_segments_from_snapshot(
                PG_SNAPSHOT, ticker="PG", name="Procter & Gamble", fiscal_year=2025,
                fiscal_year_end="06-30", segment_map={"Nonexistent Segment": "X"},
                revenue_key="Net sales", profit_key="EARNINGS BEFORE INCOME TAXES",
            )

    def test_missing_figure_raises(self):
        with pytest.raises(KeyError, match="not extractable"):
            load_segments_from_snapshot(
                PG_SNAPSHOT, ticker="PG", name="Procter & Gamble", fiscal_year=2025,
                fiscal_year_end="06-30",
                segment_map={"Beauty | Operating Segments": "Beauty"},
                revenue_key="Net sales", profit_key="Assets by Segment (not disclosed)",
            )

    def test_different_filers_use_different_profit_concepts(self):
        # The real wrinkle A02 teaches: PG's segment bottom line is
        # pretax income; CL's is operating profit. Different economics:
        # a fact the graph has to carry, not normalize away.
        _, pg_segments = load_pg()
        _, cl_segments = load_cl()
        assert pg_segments[0].profit_concept != cl_segments[0].profit_concept
        assert pg_segments[0].profit_label == "EARNINGS BEFORE INCOME TAXES"
        assert cl_segments[0].profit_label == "Operating profit"


class TestGraphConstruction:
    def test_has_segment_edges_created_automatically(self):
        g = build_graph()
        pg_segment_ids = set(g.neighbors("company:PG", kind="HAS_SEGMENT"))
        assert "segment:PG:Beauty" in pg_segment_ids
        assert len(pg_segment_ids) == 5

    def test_add_segment_before_company_raises(self):
        g = ContextGraph()
        s = Segment(company="PG", name="Beauty", net_sales=1.0, profit=1.0,
                    profit_label="p", revenue_concept="c", profit_concept="c",
                    axis=None, member=None, accession="a", filed="f")
        with pytest.raises(KeyError, match="not added yet"):
            g.add_segment(s)

    def test_edge_to_unknown_node_raises(self):
        g = ContextGraph()
        g.add_company(Company("PG", "Procter & Gamble", 80424, 2025, "06-30"))
        with pytest.raises(KeyError, match="unknown node"):
            g.add_edge("COMPETES_WITH", "company:PG", "segment:CL:Nope")


class TestTraversal:
    def test_neighbors_filtered_by_kind(self):
        g = build_graph()
        exposed = g.neighbors("segment:PG:Grooming", kind="EXPOSED_TO")
        assert exposed == ["exposure:grooming-razors"]

    def test_paths_simple_hop(self):
        g = build_graph()
        paths = g.paths("segment:PG:Grooming", "exposure:grooming-razors")
        assert paths == [["segment:PG:Grooming", "exposure:grooming-razors"]]

    def test_paths_no_route_returns_empty(self):
        g = build_graph()
        assert g.paths("segment:CL:Pet Nutrition", "exposure:grooming-razors") == []

    def test_exposures_of(self):
        g = build_graph()
        exposures = g.exposures_of("segment:CL:Pet Nutrition")
        assert [e.key for e in exposures] == ["pet-nutrition"]


class TestHeadToHeadQuery:
    def test_head_to_head_finds_both_overlaps(self):
        g = build_graph()
        matches = g.head_to_head("PG", "CL")
        pg_names = {m["a_segment"].name for m in matches}
        assert pg_names == {"Health Care", "Fabric & Home Care"}
        for m in matches:
            assert m["b_segment"].name == "Oral, Personal & Home Care (aggregate)"
            assert m["evidence"]

    def test_head_to_head_is_symmetric_regardless_of_argument_order(self):
        g = build_graph()
        forward = g.head_to_head("PG", "CL")
        backward = g.head_to_head("CL", "PG")
        assert len(forward) == len(backward) == 2

    def test_unopposed_pg_segments(self):
        g = build_graph()
        unopposed = {s.name for s in g.unopposed("PG", "CL")}
        # Beauty has no COMPETES_WITH edge in this fixture graph (only
        # Health Care and Fabric & Home Care do); Grooming and Baby/Fem/
        # Family Care have none in the real filing either.
        assert unopposed == {"Beauty", "Grooming", "Baby, Feminine & Family Care"}

    def test_unopposed_cl_pet_nutrition(self):
        g = build_graph()
        unopposed_names = {s.name for s in g.unopposed("CL", "PG")}
        assert "Pet Nutrition" in unopposed_names
