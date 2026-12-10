"""Regression tests against the bundled processed dataset (data/games.csv); no network."""
import unittest
from cfb_sharp_dog import backtest as bt
from cfb_sharp_dog.dataset import load_games
from cfb_sharp_dog.teams import CORE8, ALL17

GAMES = load_games()


class BacktestTests(unittest.TestCase):
    def test_parse_seasons(self):
        self.assertEqual(bt.parse_seasons("2024-2026"), [2024, 2025, 2026])
        self.assertEqual(bt.parse_seasons("2022,2024"), [2022, 2024])

    def test_core8_le75_record(self):
        r = bt.run(GAMES, CORE8, [2024, 2025, 2026], 75)
        o = r["overall"]
        self.assertEqual((o.w, o.l, o.p), (17, 10, 1))
        self.assertEqual({s: (x.w, x.l, x.p) for s, x in r["per_season"].items()},
                         {2024: (5, 1, 0), 2025: (8, 7, 0), 2026: (4, 2, 1)})
        self.assertEqual(len(r["pending"]), 1)          # Alabama @ Auburn 2025: no ticket data
        self.assertEqual(len(r["ticket_filtered"]), 4)  # >75% tickets

    def test_all17_le75_true_road_record(self):
        o = bt.run(GAMES, ALL17, [2024, 2025, 2026], 75)["overall"]
        self.assertEqual((o.w, o.l, o.p), (35, 21, 1))

    def test_all17_road_plus_neutral_reproduces_prior_65pct_figure(self):
        import copy
        g2 = []
        for g in GAMES:
            g = copy.copy(g)
            g.venue = "road" if g.venue == "neutral" else g.venue
            g2.append(g)
        o = bt.run(g2, ALL17, [2024, 2025, 2026], 75)["overall"]
        self.assertEqual((o.w, o.l, o.p), (39, 21, 1))

    def test_no_ticket_data_before_2024(self):
        r = bt.run(GAMES, CORE8, [2021, 2022, 2023], 75)
        self.assertEqual(r["overall"].n, 0)
        r = bt.run(GAMES, CORE8, [2022, 2023], 75, require_tickets=False)
        self.assertGreater(r["overall"].n, 0)

    def test_neutral_games_never_qualify(self):
        r = bt.run(GAMES, CORE8, [2022, 2023, 2024, 2025, 2026], 100, require_tickets=False)
        self.assertTrue(all(g.venue == "road" for g, _ in r["hits"]))

    def test_notre_dame_never_qualifies_in_history(self):
        r = bt.run(GAMES, CORE8, [2021, 2022, 2023, 2024, 2025, 2026], 100, require_tickets=False)
        self.assertFalse(any(g.bb_team_id == "87" for g, _ in r["hits"]))


if __name__ == "__main__":
    unittest.main()
