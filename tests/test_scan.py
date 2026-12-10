"""Scan parsing/classification against synthetic fixtures; no network."""
import json
import pathlib
import unittest
from cfb_sharp_dog import scan as sc
from cfb_sharp_dog.signal import QUALIFIES, PENDING, FAIL
from cfb_sharp_dog.teams import CORE8, ALL17

FX = pathlib.Path(__file__).parent / "fixtures"
load = lambda n: json.loads((FX / n).read_text())


def run(teams):
    ap = sc.parse_ap_ranks(load("espn_rankings.json"))
    an = sc.parse_an_games(load("an_scoreboard.json"))
    recs = sc.parse_espn_events(load("espn_scoreboard.json"), teams, ap, an)
    return {r["game"].event_id + ":" + r["game"].bb_team_id: r for r in recs}, sc.classify(list(
        {r["game"].event_id + ":" + r["game"].bb_team_id: r for r in recs}.values()), teams, 75)


class ScanTests(unittest.TestCase):
    def test_parse_spread(self):
        self.assertEqual(sc.parse_spread("ALA -13.5", "ALA"), -13.5)
        self.assertEqual(sc.parse_spread("CIN -13.5", "ALA"), 13.5)
        self.assertEqual(sc.parse_spread("EVEN", "ALA"), 0.0)
        self.assertIsNone(sc.parse_spread("", "ALA"))

    def test_ap_ranks(self):
        ap = sc.parse_ap_ranks(load("espn_rankings.json"))
        self.assertEqual(ap["61"], 1)
        self.assertNotIn("275", ap)

    def test_zero_ticket_percent_is_missing(self):
        an = sc.parse_an_games(load("an_scoreboard.json"))
        g, bb = sc.match_an(an, "2026-09-05T20:00Z", "Georgia Bulldogs", "Kentucky Wildcats")
        self.assertIsNone(g["spread"][bb][1])

    def test_core8_scan(self):
        by, recs = run(CORE8)
        v = {k: r["verdict"] for k, r in by.items()}
        self.assertEqual(v["1:194"].status, QUALIFIES)       # OSU @ Wisconsin, 60% tickets
        self.assertEqual(by["1:194"]["game"].bb_spread, -10.5)
        self.assertEqual(by["1:194"]["game"].bb_spread_ticket_pct, 60)
        self.assertEqual(v["2:251"].status, FAIL)            # 80% tickets
        self.assertIn("tickets", v["2:251"].reasons[0])
        self.assertEqual(v["3:61"].status, PENDING)          # no ticket data yet
        self.assertEqual(v["4:333"].status, FAIL)            # non-conference
        self.assertEqual(v["5:130"].status, FAIL)            # blue-blood is the dog
        self.assertEqual(v["6:251"].status, FAIL)            # home
        self.assertEqual(v["7:30"].status, FAIL)             # neutral
        self.assertNotIn("8:99", v)                          # LSU not in core 8
        self.assertFalse(any(k.startswith("9:") for k in v))  # finished game skipped

    def test_all17_includes_lsu(self):
        by, _ = run(ALL17)
        self.assertIn("8:99", by)

    def test_format_lists_sections(self):
        _, recs = run(CORE8)
        text = sc.format_scan(recs)
        self.assertIn("QUALIFYING (1)", text)
        self.assertIn("BET Wisconsin Badgers +10.5 ATS", text)
        self.assertIn("ticket filter pending (1)", text)


if __name__ == "__main__":
    unittest.main()
