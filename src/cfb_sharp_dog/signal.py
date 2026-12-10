"""The signal itself: pure functions, no I/O.

Rule (all must hold):
  1. The favourite is in the team set (default: core 8 blue-bloods) and AP-ranked.
  2. The favourite is on the ROAD (true road game: not neutral, not home).
  3. The opponent ("dog") is AP-unranked.
  4. It is a conference game (same conference that season; ESPN conferenceCompetition flag).
  5. The blue-blood is favoured at the close (spread < 0), so the opponent is the underdog.
  6. spread ticket % on the blue-blood <= max_ticket_pct (default 75), Action Network.
Bet: underdog against the spread at -110.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

BREAKEVEN = 110 / 210  # 52.381% at -110
WIN_PAYOUT = 100 / 110  # units won per unit risked at -110

QUALIFIES = "QUALIFIES"
PENDING = "PENDING"  # every hard rule passes but ticket % is unavailable
FAIL = "FAIL"


@dataclass
class Game:
    season: int
    bb_team_id: str
    bb_team: str
    dog_team: str
    venue: str  # 'road' | 'neutral' | 'home' (from the blue-blood's perspective)
    bb_ap_rank: Optional[int]
    dog_ap_rank: Optional[int]
    conference_game: bool
    bb_spread: Optional[float]  # blue-blood spread at the close; negative = favoured
    bb_spread_ticket_pct: Optional[float] = None
    week: str = ""
    date_utc: str = ""
    event_id: str = ""
    line_source: str = ""
    bb_score: Optional[int] = None
    dog_score: Optional[int] = None
    dog_ml: Optional[float] = None


@dataclass
class Verdict:
    status: str
    reasons: list


def evaluate(g: Game, teams: dict, max_ticket_pct: float = 75.0, require_tickets: bool = True) -> Verdict:
    """Classify a game. reasons lists every failed rule (FAIL) or the pending note (PENDING)."""
    why = []
    if g.bb_team_id not in teams:
        why.append("favourite not in team set")
    if g.bb_ap_rank is None:
        why.append("blue-blood not AP-ranked")
    if g.venue != "road":
        why.append(f"not a true road game ({g.venue})")
    if g.dog_ap_rank is not None:
        why.append(f"dog is ranked (#{g.dog_ap_rank})")
    if not g.conference_game:
        why.append("not a same-conference game")
    if g.bb_spread is None:
        why.append("no spread available")
    elif g.bb_spread >= 0:
        why.append("blue-blood not favoured")
    if why:
        return Verdict(FAIL, why)
    t = g.bb_spread_ticket_pct
    if t is None or t <= 0:  # Action Network reports 0 when it has no ticket data yet
        if require_tickets:
            return Verdict(PENDING, ["spread ticket % unavailable"])
        return Verdict(QUALIFIES, ["ticket filter skipped (no data)"])
    if t > max_ticket_pct:
        return Verdict(FAIL, [f"spread tickets on blue-blood {t:g}% > {max_ticket_pct:g}%"])
    return Verdict(QUALIFIES, [])


def grade(g: Game) -> Optional[dict]:
    """Grade the dog-ATS bet at -110 once scores exist. Dog spread = -bb_spread."""
    if g.bb_spread is None or g.bb_score is None or g.dog_score is None:
        return None
    dog_line = -g.bb_spread
    margin = g.dog_score - g.bb_score
    a = margin + dog_line
    ats = "W" if a > 0 else ("L" if a < 0 else "P")
    pnl = WIN_PAYOUT if ats == "W" else (-1.0 if ats == "L" else 0.0)
    return {"dog_line": dog_line, "dog_margin": margin, "ats": ats, "pnl": pnl, "dog_su": margin > 0}
