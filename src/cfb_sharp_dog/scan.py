"""Scan upcoming games for the signal using public ESPN + Action Network endpoints.

Parsing functions are pure (tested against fixtures); only `fetch_json` touches the network.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import re
import urllib.request
from typing import Dict, List, Optional

from .signal import FAIL, PENDING, QUALIFIES, Game, evaluate

ESPN_SB = "https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard?groups=80&limit=400&dates={d}"
ESPN_RANKINGS = "https://site.api.espn.com/apis/site/v2/sports/football/college-football/rankings"
AN_SB = "https://api.actionnetwork.com/web/v2/scoreboard/ncaaf?period=game&bookIds=15,30&division=FBS&date={d}"
AN_BOOK = "15"  # consensus-ish book used for tickets in the backtest


def fetch_json(url: str, timeout: int = 40):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip" or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
    return json.loads(raw)


# ---------------------------------------------------------------- parsing
def parse_ap_ranks(rankings_json: dict) -> Dict[str, int]:
    """team id -> rank from the 'AP Top 25' poll in ESPN's rankings payload."""
    for poll in rankings_json.get("rankings", []):
        if poll.get("name", "").startswith("AP Top 25") or poll.get("type") == "ap":
            return {str(r["team"]["id"]): r["current"] for r in poll.get("ranks", [])}
    return {}


def parse_spread(details: str, bb_abbr: str) -> Optional[float]:
    """ESPN odds 'details' ('ALA -13.5', 'EVEN') -> spread from the blue-blood's perspective."""
    d = (details or "").strip()
    if d.upper() in ("EVEN", "PK", "PICK", "PICK'EM"):
        return 0.0
    m = re.match(r"(\S+)\s+(-?[\d.]+)$", d)
    if not m:
        return None
    v = float(m.group(2))
    return v if m.group(1).upper() == bb_abbr.upper() else -v


def norm(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower().replace("miami (fl)", "miami").replace("state", "st"))


def parse_an_games(an_json: dict) -> List[dict]:
    """Flatten Action Network games to {start, teams:{norm name:id}, spread:{team_id:(value, tickets%)}}."""
    out = []
    for g in an_json.get("games", []):
        ev = g.get("markets", {}).get(AN_BOOK, {}).get("event", {})
        sp = {}
        for o in ev.get("spread", []):
            pct = (o.get("bet_info", {}).get("tickets", {}) or {}).get("percent")
            sp[o["team_id"]] = (o.get("value"), pct if pct else None)  # 0 => not populated
        out.append({
            "start": g["start_time"],
            "teams": {norm(t["full_name"]): t["id"] for t in g["teams"]},
            "spread": sp,
        })
    return out


def match_an(an_games: List[dict], start_iso: str, bb_name: str, dog_name: str):
    t = dt.datetime.fromisoformat(start_iso.replace("Z", "+00:00"))
    for g in an_games:
        gt = dt.datetime.fromisoformat(g["start"].replace("Z", "+00:00"))
        if abs((gt - t).total_seconds()) > 36 * 3600:
            continue
        bb, dog = g["teams"].get(norm(bb_name)), g["teams"].get(norm(dog_name))
        if bb is not None and dog is not None:
            return g, bb
    return None, None


def parse_espn_events(sb_json: dict, teams: dict, ap: Dict[str, int], an_games: List[dict]) -> List[dict]:
    """Return one record per game involving a team in `teams` (any venue), with a Game for evaluation."""
    recs = []
    for e in sb_json.get("events", []):
        c = e["competitions"][0]
        if c["status"]["type"]["name"] != "STATUS_SCHEDULED":
            continue
        cs = {x["homeAway"]: x for x in c["competitors"]}
        neutral = bool(c.get("neutralSite"))
        for side, other in (("away", "home"), ("home", "away")):
            b, o = cs[side], cs[other]
            if b["team"]["id"] not in teams:
                continue
            venue = "neutral" if neutral else ("road" if side == "away" else "home")
            odds = (c.get("odds") or [{}])[0]
            spread = parse_spread(odds.get("details", ""), b["team"]["abbreviation"])
            line_src = f"ESPN/{odds['provider']['name']}" if spread is not None and odds.get("provider") else ""
            g_an, bb_an_id = match_an(an_games, e["date"], b["team"]["displayName"], o["team"]["displayName"])
            tix = an_line = None
            if g_an:
                an_line, tix = g_an["spread"].get(bb_an_id, (None, None))
            if spread is None and an_line is not None:
                spread, line_src = an_line, f"ActionNetwork book {AN_BOOK}"
            note = ((c.get("notes") or [{}])[0] or {}).get("headline", "")
            game = Game(
                season=e.get("season", {}).get("year", 0), week="", date_utc=e["date"], event_id=e["id"],
                venue=venue, bb_team_id=b["team"]["id"], bb_team=b["team"]["displayName"],
                dog_team=o["team"]["displayName"], bb_ap_rank=ap.get(b["team"]["id"]),
                dog_ap_rank=ap.get(o["team"]["id"]), conference_game=bool(c.get("conferenceCompetition")),
                bb_spread=spread, bb_spread_ticket_pct=tix, line_source=line_src)
            recs.append({"game": game, "note": note, "an_matched": g_an is not None, "an_line": an_line})
    return recs


def classify(recs: List[dict], teams: dict, max_ticket_pct: float):
    for r in recs:
        r["verdict"] = evaluate(r["game"], teams, max_ticket_pct)
    return recs


# ---------------------------------------------------------------- network driver
def scan(teams: dict, max_ticket_pct: float = 75.0, days: int = 7, start: Optional[dt.date] = None) -> List[dict]:
    start = start or dt.datetime.now(dt.timezone.utc).date()
    ap = parse_ap_ranks(fetch_json(ESPN_RANKINGS))
    seen, recs = set(), []
    an_games: List[dict] = []
    for i in range(days + 1):
        d = (start + dt.timedelta(days=i)).strftime("%Y%m%d")
        try:
            an_games += parse_an_games(fetch_json(AN_SB.format(d=d)))
        except Exception:  # ticket source down => games show as PENDING
            pass
        try:
            sb = fetch_json(ESPN_SB.format(d=d))
        except Exception:
            continue
        for r in parse_espn_events(sb, teams, ap, an_games):
            if r["game"].event_id + r["game"].bb_team_id in seen:
                continue
            seen.add(r["game"].event_id + r["game"].bb_team_id)
            recs.append(r)
    return classify(recs, teams, max_ticket_pct)


def format_scan(recs: List[dict], verbose: bool = False) -> str:
    lines = []
    q = [r for r in recs if r["verdict"].status == QUALIFIES]
    p = [r for r in recs if r["verdict"].status == PENDING]
    ticket_out = [r for r in recs if r["verdict"].status == FAIL and
                  any("spread tickets" in x for x in r["verdict"].reasons)]
    def row(r):
        g = r["game"]
        t = "n/a" if g.bb_spread_ticket_pct is None else f"{g.bb_spread_ticket_pct:g}%"
        sp = "n/a" if g.bb_spread is None else f"{g.bb_spread:+g}"
        dog = "n/a" if g.bb_spread is None else f"{-g.bb_spread:+g}"
        return (f"  {g.date_utc[:16]}Z  BET {g.dog_team} {dog} ATS  (@ #{g.bb_ap_rank} {g.bb_team}, bb spread {sp}, "
                f"bb spread tickets {t}, {g.line_source or 'no line'})")
    lines.append(f"QUALIFYING ({len(q)}):")
    lines += [row(r) for r in q] or ["  none"]
    lines.append(f"CANDIDATES, ticket filter pending ({len(p)}):")
    lines += [row(r) for r in p] or ["  none"]
    if ticket_out:
        lines.append(f"Passed structure but filtered by tickets >cap ({len(ticket_out)}):")
        lines += [row(r) for r in ticket_out]
    if verbose:
        lines.append("All team-set games in window and why they do/don't qualify:")
        for r in recs:
            g, v = r["game"], r["verdict"]
            where = {"road": "@", "neutral": "vs(N)", "home": "vs"}[g.venue]
            lines.append(f"  {g.date_utc[:10]} {g.bb_team} {where} {g.dog_team} [{v.status}] "
                         f"{'; '.join(v.reasons) or 'all rules pass'} | {r['note']}")
    return "\n".join(lines)
