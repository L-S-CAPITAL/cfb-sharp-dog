"""Generates the SYNTHETIC fixtures used by test_scan.py (shapes copied from the real ESPN / Action Network
payloads; teams/lines are invented to exercise each branch). Run: python tests/fixtures/make_fixtures.py"""
import json, pathlib
here = pathlib.Path(__file__).parent

def team(i, name, abbr): return {"id": i, "displayName": name, "abbreviation": abbr}
def event(eid, date, away, home, details, conf=True, neutral=False, status="STATUS_SCHEDULED"):
    return {"id": eid, "date": date, "season": {"year": 2026}, "competitions": [{
        "status": {"type": {"name": status}}, "neutralSite": neutral, "conferenceCompetition": conf,
        "notes": [], "odds": [{"details": details, "provider": {"name": "DraftKings"}}] if details else [],
        "competitors": [{"homeAway": "away", "team": away}, {"homeAway": "home", "team": home}]}]}

OSU = team("194", "Ohio State Buckeyes", "OSU"); WIS = team("275", "Wisconsin Badgers", "WIS")
TEX = team("251", "Texas Longhorns", "TEX"); ARK = team("8", "Arkansas Razorbacks", "ARK")
UGA = team("61", "Georgia Bulldogs", "UGA"); KY = team("96", "Kentucky Wildcats", "UK")
LSU = team("99", "LSU Tigers", "LSU"); AUB = team("2", "Auburn Tigers", "AUB")
ALA = team("333", "Alabama Crimson Tide", "ALA"); VAN = team("238", "Vanderbilt Commodores", "VAN")
MICH = team("130", "Michigan Wolverines", "MICH"); MSU = team("127", "Michigan State Spartans", "MSU")
USC = team("30", "USC Trojans", "USC"); UCLA = team("26", "UCLA Bruins", "UCLA")
events = [
    event("1", "2026-09-05T16:00Z", OSU, WIS, "OSU -10.5"),                 # qualifies (tickets 60)
    event("2", "2026-09-05T19:00Z", TEX, ARK, "TEX -7"),                    # tickets 80 -> filtered
    event("3", "2026-09-05T20:00Z", UGA, KY, "UGA -12"),                    # no tickets -> pending
    event("4", "2026-09-05T20:00Z", ALA, VAN, "ALA -20", conf=False),       # non-conference -> fail
    event("5", "2026-09-05T20:00Z", MICH, MSU, "MSU -2.5"),                 # blue-blood is the dog -> fail
    event("6", "2026-09-05T23:00Z", ARK, TEX, "TEX -7"),                    # blue-blood at home -> fail
    event("7", "2026-09-05T23:00Z", USC, UCLA, "USC -3", neutral=True),     # neutral -> fail
    event("8", "2026-09-05T23:00Z", LSU, AUB, "LSU -3"),                    # LSU not in core8 (in all17)
    event("9", "2026-09-05T23:00Z", UGA, KY, "UGA -12", status="STATUS_FINAL"),  # finished -> skipped
]
(here / "espn_scoreboard.json").write_text(json.dumps({"events": events}, indent=1))

def an_game(start, a, b, tickets_a_pct, spread_a):
    sp = []
    for tid, val, pct in ((a[0], spread_a, tickets_a_pct), (b[0], -spread_a, 100 - tickets_a_pct if tickets_a_pct else 0)):
        sp.append({"team_id": tid, "value": val, "bet_info": {"tickets": {"percent": pct}}})
    return {"start_time": start, "teams": [{"id": a[0], "full_name": a[1]}, {"id": b[0], "full_name": b[1]}],
            "markets": {"15": {"event": {"spread": sp}}}}
an = {"games": [
    an_game("2026-09-05T16:00:00.000Z", (1, "Ohio State Buckeyes"), (2, "Wisconsin Badgers"), 60, -10.5),
    an_game("2026-09-05T19:00:00.000Z", (3, "Texas Longhorns"), (4, "Arkansas Razorbacks"), 80, -7),
    an_game("2026-09-05T20:00:00.000Z", (5, "Georgia Bulldogs"), (6, "Kentucky Wildcats"), 0, -12),
]}
(here / "an_scoreboard.json").write_text(json.dumps(an, indent=1))
rk = {"rankings": [{"name": "AP Top 25", "ranks": [
    {"current": i + 1, "team": {"id": t}} for i, t in enumerate(["61", "194", "251", "130", "30", "99", "333"])]}]}
(here / "espn_rankings.json").write_text(json.dumps(rk, indent=1))
