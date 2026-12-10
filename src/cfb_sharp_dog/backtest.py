"""Backtest: replay the signal over data/games.csv."""
from __future__ import annotations

import csv
from collections import defaultdict
from typing import Dict, List, Optional, Sequence

from .signal import FAIL, PENDING, QUALIFIES, Game, evaluate, grade
from .stats import Record, record

TICKET_SEASONS = (2024, 2025, 2026)  # Action Network spread ticket % only exists for these


def parse_seasons(spec: str) -> List[int]:
    """'2024-2026' | '2024,2026' | '2025'"""
    out = []
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return sorted(set(out))


def run(games: Sequence[Game], teams: dict, seasons: Sequence[int], max_ticket_pct: float = 75.0,
        require_tickets: bool = True) -> Dict:
    hits, pending, ticket_filtered = [], [], []
    for g in games:
        if g.season not in seasons:
            continue
        v = evaluate(g, teams, max_ticket_pct, require_tickets)
        gr = grade(g)
        if gr is None:
            continue
        item = (g, gr)
        if v.status == QUALIFIES:
            hits.append(item)
        elif v.status == PENDING:
            pending.append(item)
        elif any("spread tickets on blue-blood" in r for r in v.reasons):
            ticket_filtered.append(item)
    per = defaultdict(list)
    for g, gr in hits:
        per[g.season].append(gr)
    return {
        "hits": hits, "pending": pending, "ticket_filtered": ticket_filtered,
        "overall": record([gr for _, gr in hits]),
        "per_season": {s: record(per[s]) for s in sorted(seasons) if s in per},
        "su_upsets": sum(gr["dog_su"] for _, gr in hits),
    }


def write_csv(path, hits):
    cols = ["season", "week", "date_utc", "bb_team", "bb_ap_rank", "dog_team", "bb_spread", "dog_line",
            "bb_spread_ticket_pct", "bb_score", "dog_score", "dog_margin", "dog_ats", "dog_su", "pnl_110",
            "line_source", "espn_event_id"]
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for g, gr in sorted(hits, key=lambda x: (x[0].date_utc, x[0].event_id)):
            w.writerow([g.season, g.week, g.date_utc, g.bb_team, g.bb_ap_rank, g.dog_team, g.bb_spread,
                        gr["dog_line"], g.bb_spread_ticket_pct, g.bb_score, g.dog_score, gr["dog_margin"],
                        gr["ats"], gr["dog_su"], round(gr["pnl"], 4), g.line_source, g.event_id])


def summary_block(title: str, res: Dict) -> str:
    lines = [f"== {title}"]
    for s, r in res["per_season"].items():
        lines.append(f"  {s}        {r.fmt()}")
    lines.append(f"  TOTAL       {res['overall'].fmt()}  | dog outright wins {res['su_upsets']}")
    lines.append(f"  (excluded: {len(res['ticket_filtered'])} games with spread tickets above the cap; "
                 f"{len(res['pending'])} otherwise-qualifying games with no ticket data)")
    return "\n".join(lines)
