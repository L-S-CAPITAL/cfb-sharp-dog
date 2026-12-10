"""Load the processed historical dataset (data/games.csv)."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Optional

from .signal import Game

DEFAULT_DATA = Path(__file__).resolve().parents[2] / "data" / "games.csv"


def _f(x: str) -> Optional[float]:
    x = (x or "").strip()
    return float(x) if x else None


def _i(x: str) -> Optional[int]:
    x = (x or "").strip()
    return int(float(x)) if x else None


def load_games(path=None) -> List[Game]:
    path = Path(path) if path else DEFAULT_DATA
    out = []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            out.append(Game(
                season=int(r["season"]), week=r["week"], date_utc=r["date_utc"], event_id=r["espn_event_id"],
                venue=r["venue"], bb_team_id=r["bb_team_id"], bb_team=r["bb_team"], dog_team=r["dog_team"],
                bb_ap_rank=_i(r["bb_ap_rank"]), dog_ap_rank=_i(r["dog_ap_rank"]),
                conference_game=r["conference_game"].strip().lower() == "true",
                bb_spread=_f(r["bb_spread"]), line_source=r["line_source"],
                bb_spread_ticket_pct=_f(r["bb_spread_ticket_pct"]),
                bb_score=_i(r["bb_score"]), dog_score=_i(r["dog_score"]), dog_ml=_f(r["dog_ml_close"]),
            ))
    return out
