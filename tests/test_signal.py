import unittest
from cfb_sharp_dog.signal import Game, evaluate, grade, QUALIFIES, PENDING, FAIL
from cfb_sharp_dog.teams import CORE8, ALL17, resolve_teams
from cfb_sharp_dog.stats import Record, record, binom_sf


def mk(**kw):
    base = dict(season=2025, bb_team_id="194", bb_team="Ohio State", dog_team="Purdue", venue="road",
                bb_ap_rank=3, dog_ap_rank=None, conference_game=True, bb_spread=-10.5, bb_spread_ticket_pct=60.0,
                bb_score=30, dog_score=20)
    base.update(kw)
    return Game(**base)


class SignalTests(unittest.TestCase):
    def test_base_case_qualifies(self):
        self.assertEqual(evaluate(mk(), CORE8).status, QUALIFIES)

    def test_ticket_threshold_is_inclusive_at_75(self):
        self.assertEqual(evaluate(mk(bb_spread_ticket_pct=75.0), CORE8).status, QUALIFIES)
        v = evaluate(mk(bb_spread_ticket_pct=76.0), CORE8)
        self.assertEqual(v.status, FAIL)
        self.assertIn("tickets", v.reasons[0])

    def test_custom_threshold(self):
        self.assertEqual(evaluate(mk(bb_spread_ticket_pct=60.0), CORE8, max_ticket_pct=50).status, FAIL)

    def test_missing_tickets_pending_or_skipped(self):
        self.assertEqual(evaluate(mk(bb_spread_ticket_pct=None), CORE8).status, PENDING)
        self.assertEqual(evaluate(mk(bb_spread_ticket_pct=0), CORE8).status, PENDING)  # AN reports 0 when empty
        self.assertEqual(evaluate(mk(bb_spread_ticket_pct=None), CORE8, require_tickets=False).status, QUALIFIES)

    def test_true_road_only(self):
        self.assertEqual(evaluate(mk(venue="neutral"), CORE8).status, FAIL)
        self.assertEqual(evaluate(mk(venue="home"), CORE8).status, FAIL)

    def test_dog_must_be_unranked(self):
        self.assertEqual(evaluate(mk(dog_ap_rank=22), CORE8).status, FAIL)

    def test_blue_blood_must_be_ranked(self):
        self.assertEqual(evaluate(mk(bb_ap_rank=None), CORE8).status, FAIL)

    def test_conference_game_required(self):
        self.assertEqual(evaluate(mk(conference_game=False), CORE8).status, FAIL)

    def test_blue_blood_must_be_favoured(self):
        self.assertEqual(evaluate(mk(bb_spread=1.5), CORE8).status, FAIL)
        self.assertEqual(evaluate(mk(bb_spread=0.0), CORE8).status, FAIL)  # pick'em: no underdog
        self.assertEqual(evaluate(mk(bb_spread=None), CORE8).status, FAIL)

    def test_team_set(self):
        lsu = mk(bb_team_id="99", bb_team="LSU")
        self.assertEqual(evaluate(lsu, CORE8).status, FAIL)
        self.assertEqual(evaluate(lsu, ALL17).status, QUALIFIES)

    def test_notre_dame_in_core8_but_needs_conference_flag(self):
        self.assertIn("87", CORE8)
        nd = mk(bb_team_id="87", bb_team="Notre Dame", conference_game=False)  # typical: independent
        self.assertEqual(evaluate(nd, CORE8).status, FAIL)

    def test_resolve_teams(self):
        self.assertEqual(set(resolve_teams("core8")), set(CORE8))
        self.assertEqual(len(resolve_teams("all17")), 17)
        self.assertEqual(set(resolve_teams("Alabama, 194")), {"333", "194"})
        with self.assertRaises(ValueError):
            resolve_teams("Not A Team")

    def test_grade_ats(self):
        # OSU -10.5, wins by 10 -> dog covers
        self.assertEqual(grade(mk(bb_score=30, dog_score=20))["ats"], "W")
        # wins by 11 -> dog loses
        self.assertEqual(grade(mk(bb_score=31, dog_score=20))["ats"], "L")
        # push on whole number
        self.assertEqual(grade(mk(bb_spread=-10.0, bb_score=30, dog_score=20))["ats"], "P")
        g = grade(mk(bb_score=20, dog_score=24))
        self.assertTrue(g["dog_su"])
        self.assertEqual(g["ats"], "W")
        self.assertIsNone(grade(mk(bb_score=None)))

    def test_pnl_and_roi(self):
        r = record([{"ats": "W", "pnl": 100 / 110}, {"ats": "L", "pnl": -1.0}, {"ats": "P", "pnl": 0.0}])
        self.assertEqual((r.w, r.l, r.p, r.n), (1, 1, 1, 3))
        self.assertAlmostEqual(r.cover_pct, 50.0)
        self.assertAlmostEqual(r.roi_pct, 100 * (100 / 110 - 1) / 3)

    def test_binomial(self):
        self.assertAlmostEqual(binom_sf(0, 10, 0.5), 1.0)
        self.assertAlmostEqual(binom_sf(10, 10, 0.5), 0.5 ** 10)
        self.assertAlmostEqual(binom_sf(6, 10, 0.5), 386 / 1024)
        # 39-21 vs breakeven (matches the earlier 17-team result of p~0.033)
        self.assertAlmostEqual(Record(w=39, l=21, p=1).p_value, 0.033, places=3)


if __name__ == "__main__":
    unittest.main()
