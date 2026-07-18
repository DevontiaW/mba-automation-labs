"""The context graph: layer 3 of the substrate.

`accounting_primitives` computes (ratios, CVP, variances...).
`policies` governs (what an agent's output is and isn't allowed to claim).
This module knows WHO the numbers belong to: which company, which segment
of that company, and how that segment relates to everyone else's:
a competitor at the same table, or a market nobody else is even in.

Company and Segment are typed nodes built straight from the segment
snapshots `accounting_primitives.edgar.load_or_fetch_segment_groups`
fetches; every Segment carries the same provenance discipline as A01:
concept tag, axis/member, accession, filed date. Edge is a typed,
evidenced relationship between two node ids. ContextGraph is a plain
adjacency-list graph over these: no graph library dependency needed. Two
companies and a dozen segments do not need one.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Company:
    """One filer. fiscal_year_end is 'MM-DD'; comparing two companies'
    same-numbered fiscal year silently compares different twelve-month
    windows unless this is checked (the A01 lesson, still true here)."""

    ticker: str
    name: str
    cik: int
    fiscal_year: int
    fiscal_year_end: str

    @property
    def id(self) -> str:
        return f"company:{self.ticker}"


@dataclass(frozen=True)
class Segment:
    """One reportable segment, with the provenance of every figure on it.

    `profit` is whatever bottom line the FILER itself uses to sum its
    segments; that line is not the same concept across filers (see
    `profit_concept`), which is itself a finding the graph needs to carry
    rather than paper over.
    """

    company: str            # the owning Company's ticker
    name: str
    net_sales: float
    profit: float
    profit_label: str       # as the filing itself labels the bottom line
    revenue_concept: str    # us-gaap tag backing net_sales
    profit_concept: str     # us-gaap tag backing profit
    axis: str | None
    member: str | None
    accession: str
    filed: str
    unit: str = "USD"
    scale: str = "millions"
    is_reportable: bool = True   # False for a disclosed rollup/subtotal,
                                  # not itself one of the filer's segments

    @property
    def id(self) -> str:
        return f"segment:{self.company}:{self.name}"

    @property
    def margin(self) -> float:
        if not self.net_sales:
            raise ValueError(f"{self.id}: net sales is zero; margin undefined")
        return self.profit / self.net_sales


@dataclass(frozen=True)
class Exposure:
    """A category/market exposure a segment carries, not a company or a
    segment itself, just a labeled node other nodes can be EXPOSED_TO."""

    key: str
    description: str

    @property
    def id(self) -> str:
        return f"exposure:{self.key}"


@dataclass(frozen=True)
class Edge:
    """A typed, evidenced relationship between two node ids."""

    kind: str       # HAS_SEGMENT | COMPETES_WITH | EXPOSED_TO
    source: str
    target: str
    evidence: str = ""


EDGE_KINDS = {"HAS_SEGMENT", "COMPETES_WITH", "EXPOSED_TO"}


class ContextGraph:
    """Adjacency-list graph over Company / Segment / Exposure nodes."""

    def __init__(self):
        self.companies: dict[str, Company] = {}
        self.segments: dict[str, Segment] = {}
        self.exposures: dict[str, Exposure] = {}
        self.edges: list[Edge] = []
        self._adj: dict[str, list[Edge]] = {}

    # -- construction ---------------------------------------------------

    def add_company(self, company: Company) -> None:
        self.companies[company.id] = company

    def add_segment(self, segment: Segment) -> None:
        company_id = f"company:{segment.company}"
        if company_id not in self.companies:
            raise KeyError(f"{segment.id}: company {segment.company!r} not added yet")
        self.segments[segment.id] = segment
        self.add_edge("HAS_SEGMENT", company_id, segment.id,
                      evidence=f"accession {segment.accession}, filed {segment.filed}")

    def add_exposure(self, exposure: Exposure) -> None:
        self.exposures[exposure.id] = exposure

    def _known(self, node_id: str) -> bool:
        return node_id in self.companies or node_id in self.segments or node_id in self.exposures

    def add_edge(self, kind: str, source: str, target: str, evidence: str = "") -> None:
        if kind not in EDGE_KINDS:
            raise ValueError(f"unknown edge kind {kind!r} (must be one of {sorted(EDGE_KINDS)})")
        for node in (source, target):
            if not self._known(node):
                raise KeyError(f"edge references unknown node {node!r}")
        edge = Edge(kind, source, target, evidence)
        self.edges.append(edge)
        self._adj.setdefault(source, []).append(edge)

    # -- traversal --------------------------------------------------------

    def neighbors(self, node_id: str, kind: str | None = None) -> list[str]:
        """Node ids reachable by one outgoing edge, optionally filtered by
        edge kind."""
        return [e.target for e in self._adj.get(node_id, []) if kind is None or e.kind == kind]

    def edges_from(self, node_id: str, kind: str | None = None) -> list[Edge]:
        return [e for e in self._adj.get(node_id, []) if kind is None or e.kind == kind]

    def paths(self, source: str, target: str, max_depth: int = 4) -> list[list[str]]:
        """Every simple path source -> target within max_depth hops. Plain
        DFS: the graph is a handful of nodes; nothing smarter earns its
        complexity here."""
        results: list[list[str]] = []

        def dfs(node: str, path: list[str], depth: int) -> None:
            if node == target:
                results.append(list(path))
                return
            if depth >= max_depth:
                return
            for edge in self._adj.get(node, []):
                if edge.target not in path:
                    path.append(edge.target)
                    dfs(edge.target, path, depth + 1)
                    path.pop()

        dfs(source, [source], 0)
        return results

    # -- the agent query: where do two companies actually compete? -------

    def head_to_head(self, company_a: str, company_b: str) -> list[dict]:
        """Every COMPETES_WITH edge directly linking a segment of
        company_a to a segment of company_b, with both segments and the
        edge's evidence attached."""
        a_segments = set(self.neighbors(f"company:{company_a}", kind="HAS_SEGMENT"))
        b_segments = set(self.neighbors(f"company:{company_b}", kind="HAS_SEGMENT"))
        matches = []
        for edge in self.edges:
            if edge.kind != "COMPETES_WITH":
                continue
            if edge.source in a_segments and edge.target in b_segments:
                pair = (edge.source, edge.target)
            elif edge.source in b_segments and edge.target in a_segments:
                pair = (edge.target, edge.source)
            else:
                continue
            matches.append({
                "a_segment": self.segments[pair[0]],
                "b_segment": self.segments[pair[1]],
                "evidence": edge.evidence,
            })
        return matches

    def unopposed(self, company: str, versus: str) -> list[Segment]:
        """company's segments with no COMPETES_WITH edge touching any
        segment of `versus`: where that company has no head-to-head
        rival in this graph."""
        opposed_ids = set()
        for m in self.head_to_head(company, versus):
            opposed_ids.add(m["a_segment"].id)
            opposed_ids.add(m["b_segment"].id)
        segment_ids = self.neighbors(f"company:{company}", kind="HAS_SEGMENT")
        return [self.segments[sid] for sid in segment_ids if sid not in opposed_ids]

    def exposures_of(self, node_id: str) -> list[Exposure]:
        return [self.exposures[eid] for eid in self.neighbors(node_id, kind="EXPOSED_TO")]


# --------------------------------------------------------- snapshot loader


def load_segments_from_snapshot(snapshot: dict, ticker: str, name: str, fiscal_year: int,
                                fiscal_year_end: str, segment_map: dict,
                                revenue_key: str = "Net sales",
                                profit_key: str | None = None) -> tuple:
    """Build a typed Company and its Segments from one
    `edgar.load_or_fetch_segment_groups` snapshot.

    `segment_map` whitelists which groups in the snapshot are real
    reportable segments: a filing's R-file also carries the consolidated
    total, an unallocated Corporate line, and (for a filer like Colgate
    that discloses geography-within-product-line) rollup subtotals, none
    of which are themselves a segment. Keys are the snapshot's group
    labels; values are either a display name (str) or a
    (display_name, is_reportable) pair for a disclosed-but-not-reportable
    rollup group.

    `profit_key` is the figure the FILER itself treats as the segment
    bottom line (e.g. "EARNINGS BEFORE INCOME TAXES" for P&G, "Operating
    profit" for Colgate); different filers use different concepts here,
    which this loader records rather than silently normalizes away.
    """
    by_label = {g["label"]: g for g in snapshot["groups"]}
    company = Company(ticker=ticker, name=name, cik=snapshot["cik"],
                      fiscal_year=fiscal_year, fiscal_year_end=fiscal_year_end)

    segments = []
    for group_label, mapped in segment_map.items():
        if group_label not in by_label:
            raise KeyError(f"{ticker}: no group {group_label!r} in this snapshot; "
                           f"available: {sorted(by_label)}")
        display_name, is_reportable = mapped if isinstance(mapped, tuple) else (mapped, True)
        g = by_label[group_label]
        pkey = profit_key or next(k for k in g["figures"] if k != revenue_key)
        for key in (revenue_key, pkey):
            if key not in g["figures"] or g["figures"][key] is None:
                raise KeyError(f"{ticker}/{group_label}: {key!r} not extractable from this filing")
        segments.append(Segment(
            company=ticker, name=display_name,
            net_sales=g["figures"][revenue_key], profit=g["figures"][pkey],
            profit_label=pkey, revenue_concept=g["concepts"][revenue_key],
            profit_concept=g["concepts"][pkey], axis=g["axis"], member=g["member"],
            accession=snapshot["accession"], filed=snapshot["filed"],
            unit=snapshot.get("unit", "USD"), is_reportable=is_reportable,
        ))
    return company, segments
