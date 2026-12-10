from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

from . import backtest as bt
from .dataset import DEFAULT_DATA, load_games
from .teams import resolve_teams


def cmd_backtest(a) -> int:
    teams = resolve_teams(a.teams)
    seasons = bt.parse_seasons(a.seasons)
    games = load_games(a.data)
    res = bt.run(games, teams, seasons, a.max_ticket, require_tickets=not a.allow_missing_tickets)
    label = f"{a.teams} <= {a.max_ticket:g}% spread tickets, seasons {a.seasons}"
    text = [f"cfb-sharp-dog backtest | bet: unranked conference dog ATS at -110 | true road games only",
            f"teams: {', '.join(teams.values())}", "",
            bt.summary_block(label, res)]
    for spec in a.compare or []:
        ct = resolve_teams(spec)
        text += ["", bt.summary_block(f"COMPARISON {spec} <= {a.max_ticket:g}% spread tickets, seasons {a.seasons}",
                                      bt.run(games, ct, seasons, a.max_ticket, require_tickets=not a.allow_missing_tickets))]
    out = "\n".join(text)
    print(out)
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    tag = f"{a.teams.replace(',', '+')}_le{a.max_ticket:g}_{a.seasons}"
    bt.write_csv(outdir / f"backtest_{tag}.csv", res["hits"])
    (outdir / f"summary_{tag}.txt").write_text(out + "\n")
    print(f"\nwrote {outdir}/backtest_{tag}.csv and summary_{tag}.txt")
    return 0


def cmd_scan(a) -> int:
    from . import scan as sc
    teams = resolve_teams(a.teams)
    start = dt.date.fromisoformat(a.start) if a.start else None
    recs = sc.scan(teams, a.max_ticket, a.days, start)
    print(f"scan {start or dt.datetime.now(dt.timezone.utc).date()} +{a.days}d | teams: {', '.join(teams.values())} | "
          f"tickets <= {a.max_ticket:g}%")
    print(sc.format_scan(recs, a.verbose))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="cfb-sharp-dog", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backtest", help="replay the signal on data/games.csv")
    b.add_argument("--teams", default="core8", help="core8 (default) | all17 | comma list of ids/names")
    b.add_argument("--max-ticket", type=float, default=75.0, help="max %% of spread tickets on the blue-blood (default 75)")
    b.add_argument("--seasons", default="2024-2026", help="e.g. 2024-2026 (ticket data exists only for these)")
    b.add_argument("--allow-missing-tickets", action="store_true",
                   help="treat games with no ticket data as passing the ticket filter (needed to test pre-2024 seasons)")
    b.add_argument("--data", default=str(DEFAULT_DATA))
    b.add_argument("--compare", action="append", help="also report another team set, e.g. --compare all17")
    b.add_argument("--out", default="results")
    b.set_defaults(fn=cmd_backtest)
    s = sub.add_parser("scan", help="find the signal in upcoming games (live ESPN + Action Network)")
    s.add_argument("--teams", default="core8")
    s.add_argument("--max-ticket", type=float, default=75.0)
    s.add_argument("--days", type=int, default=7, help="look-ahead window in days (default 7)")
    s.add_argument("--start", help="YYYY-MM-DD (default today, UTC)")
    s.add_argument("-v", "--verbose", action="store_true", help="list every team-set game and why it fails")
    s.set_defaults(fn=cmd_scan)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
