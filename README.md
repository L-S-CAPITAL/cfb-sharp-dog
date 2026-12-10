# cfb-sharp-dog

A small, dependency-free Python CLI for one college football betting angle:

> **Bet the unranked conference underdog against the spread when a ranked core-8 blue-blood is a *road* favourite and 75% or less of spread tickets are on the blue-blood.**

This is research code, not betting advice. The historical result is **not statistically significant** (see below).

## The rule (exactly)

All of these must hold; the bet is the **underdog ATS at -110**.

| # | Condition | How it is defined here |
|---|-----------|------------------------|
| 1 | Favourite is a **core-8 blue-blood** and AP-ranked | Alabama, Ohio State, Michigan, Texas, Oklahoma, USC, Notre Dame, Georgia (ESPN team ids in `teams.py`). Ranked = in the latest AP Top 25 published *before kickoff*. |
| 2 | Blue-blood is on the **road** | True road game only: ESPN `neutralSite = false` and the blue-blood is the away team. Neutral-site games (rivalry games, conference title games, bowls) do **not** qualify. |
| 3 | Dog is **unranked** | Not in that AP Top 25. |
| 4 | **Same conference that season** | ESPN `conferenceCompetition` flag, which is season-accurate, so realignment is handled. |
| 5 | Blue-blood is **favoured at the close** | Spread on the blue-blood < 0 (pick'em does not qualify). |
| 6 | **<= 75% of spread tickets on the blue-blood** | Action Network, book 15 spread ticket %. Inclusive: exactly 75% qualifies. |

**Notre Dame note:** Notre Dame is an independent, so it only qualifies in a game ESPN flags as a conference game. It is kept in the core-8 list as requested, but it effectively never qualifies. It appears in none of the 163 historical candidate games.

## Results

Window: **2024-2026** (the only seasons with spread ticket data). Flat 1u at -110. Break-even is 52.38%. Cover % excludes pushes. p-value is one-sided binomial: the chance of at least that many covers in W+L decisions if the true cover rate were 52.38%.

> **The 65% figure is not the core-8 number.** The 39-21-1 / 65.0% / +23.7% ROI result came from the **17-team** blue-blood list, and it included 4 neutral-site games. The rule as written above (core 8, true road only) went **17-10-1, 63.0%, +19.5% ROI, p = 0.18** over 28 games.

### Core 8, spread tickets <= 75% (the rule) — `results/backtest_core8_le75_2024-2026.csv`

| Season | Games | ATS (W-L-P) | Cover % | ROI | p-value |
|--------|------:|-------------|--------:|----:|--------:|
| 2024 | 6 | 5-1-0 | 83.3% | +59.1% | 0.133 |
| 2025 | 15 | 8-7-0 | 53.3% | +1.8% | 0.574 |
| 2026 | 7 | 4-2-1 | 66.7% | +23.4% | 0.389 |
| **Total** | **28** | **17-10-1** | **63.0%** | **+19.5%** | **0.182** |

Dogs won outright in 7 of the 28 games.

### 17-team list, spread tickets <= 75%, true road only (comparison) — `results/backtest_all17_le75_2024-2026.csv`

| Season | Games | ATS (W-L-P) | Cover % | ROI | p-value |
|--------|------:|-------------|--------:|----:|--------:|
| 2024 | 19 | 12-7-0 | 63.2% | +20.6% | 0.240 |
| 2025 | 24 | 15-9-0 | 62.5% | +19.3% | 0.216 |
| 2026 | 14 | 8-5-1 | 61.5% | +16.2% | 0.353 |
| **Total** | **57** | **35-21-1** | **62.5%** | **+19.0%** | **0.083** |

The 17 teams are the core 8 plus LSU, Florida, Penn State, Nebraska, Tennessee, Auburn, Clemson, Florida State and Miami. Adding the 4 neutral-site games (all dog covers) gives the earlier 39-21-1, 65.0%, +23.7%, p = 0.033. This is reproduced in `tests/test_backtest.py`.

### Context

- Core 8, tickets **> 75%** (excluded by the rule): 4 games, 2-2 ATS (Georgia–Kentucky 80% W, Alabama–Kentucky 79% L, Georgia–Arkansas 76% L, Alabama–Vanderbilt 80% W). That is too small to say anything about whether the filter matters.
- Core 8 with **no ticket filter**, true road, 2022-2026 (`--allow-missing-tickets --max-ticket 100`): 73 games, 42-30-1, 58.3%, +11.2% ROI, p = 0.186. Spread tickets are unavailable before 2024, so 2022-23 cannot be filtered.
- 1 otherwise-qualifying core-8 game has no ticket data (Alabama at Auburn, 2025) and is excluded.
- 4 core-8 neutral-site games in 2024-26 (Georgia–Florida, Texas–Oklahoma) are excluded by the road rule.

### Reading these numbers honestly

- **Not significant.** 28 games is a tiny sample. A 63% cover rate has about an 18% chance of arising by luck against a 52.38% break-even. Roughly 1 in 5.5.
- **Post-hoc selection.** The <= 75% cut, the core-8 list and the road-only requirement were chosen after seeing earlier results, and the threshold was not tuned on held-out data. Treat any p-value as optimistic. With multiple filter choices tried, the true chance of a fluke is higher than shown.
- **Season concentration.** 2024 (5-1) drives much of the edge. 2025 was 8-7, roughly break-even.
- **ROI assumes -110 and the closing line**, which you may not get in practice.

## Caveats and data limits

- **Ticket data only exists for 2024-2026.** Action Network's public endpoint returns no spread ticket % for earlier seasons, so the full rule cannot be tested before 2024.
- **Action Network tickets are from tracked books**, not the whole market. Book 15 is the consensus-style book used here. Percentages are of bets counted by AN's tracked-book feed.
- **Scan uses *current* tickets and lines**, not closing ones, so a game can flip in or out of the filter before kickoff.
- **Lines:** 2024-25 are the ESPN BET close and 2026 is the DraftKings close (ESPN odds API). 2022-23 lines (only used in the no-ticket context) are a mix of ESPN consensus/DraftKings, and some are "current" rather than closing values.
- **Rankings are AP only** (not CFP or Coaches). "Latest poll before kickoff" means a team ranked after Sunday's release counts as ranked that week.
- ESPN and Action Network are unofficial public endpoints that can change or disappear. No API keys are needed or used.
- Two games had conflicting lines between ESPN and Action Network in earlier work (>= 2 points apart). ESPN's line is used throughout.

## Data sources

| Data | Source |
|------|--------|
| Schedules, scores, neutral-site and conference flags | ESPN public scoreboard API: `https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard` |
| AP Top 25 by week (history) | ESPN core API: `https://sports.core.api.espn.com/v2/sports/football/leagues/college-football/seasons/{year}/types/2/weeks/{week}/rankings/1` |
| AP Top 25 (current, scan) | `https://site.api.espn.com/apis/site/v2/sports/football/college-football/rankings` |
| Spreads and moneylines | ESPN core odds API: `https://sports.core.api.espn.com/v2/sports/football/leagues/college-football/events/{id}/competitions/{id}/odds` (and the scoreboard `odds` field for the scan) |
| Spread ticket % | Action Network public scoreboard: `https://api.actionnetwork.com/web/v2/scoreboard/ncaaf?period=game&bookIds=15,30&division=FBS&date=YYYYMMDD` (history used `season=&week=`) |

`data/games.csv` is the processed dataset: 163 candidate games from 2021-2026 where a 17-list blue-blood was AP-ranked, on the road or at a neutral site, in a conference game against an AP-unranked opponent. Games where the blue-blood was not the favourite are in the file and are dropped by the filter. `scripts/legacy_pipeline/` holds the original fetch scripts used to build it. They need the ~126 MB raw cache that is **not** committed, and `prior_summary_stats.txt` is the earlier analysis output.

## Install and run

Python 3.9+, no third-party packages.

```bash
pip install -e .          # or: export PYTHONPATH=src and use `python -m cfb_sharp_dog`
```

### `backtest`

```bash
cfb-sharp-dog backtest                                   # core 8, <=75%, 2024-2026 (the rule)
cfb-sharp-dog backtest --compare all17                   # add the 17-team comparison
cfb-sharp-dog backtest --teams all17 --max-ticket 70     # different team set / threshold
cfb-sharp-dog backtest --teams "Alabama,Georgia" --seasons 2025
cfb-sharp-dog backtest --seasons 2022-2026 --allow-missing-tickets --max-ticket 100   # no ticket filter
```

Options: `--teams core8|all17|ids/names`, `--max-ticket N`, `--seasons 2024-2026`, `--data PATH`, `--out DIR`, `--compare SET` (repeatable), `--allow-missing-tickets`. It writes `results/backtest_<set>_le<N>_<seasons>.csv` (one row per bet) and `summary_*.txt`.

### `scan`

```bash
cfb-sharp-dog scan                  # next 7 days, core 8, <=75%
cfb-sharp-dog scan --days 14 -v     # -v lists every team-set game and why it passes/fails
cfb-sharp-dog scan --teams all17 --start 2026-12-18
```

Prints:

- **QUALIFYING:** every rule passes, including tickets <= 75%. Shows the dog, its spread, the blue-blood's spread and the current spread ticket %.
- **CANDIDATES, ticket filter pending:** every structural rule passes but Action Network has no ticket % yet (it reports 0). Re-run closer to kickoff.
- Games that pass the structure but have more than 75% tickets on the blue-blood are listed separately.

`results/scan_2026-12-10.txt` is a sample run. Dec 10 falls in conference-championship and bowl season, and bowls and CFP games are neutral or non-conference, so nothing qualified.

### Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

28 tests: filter logic, grading and p-values, a regression of the record against `data/games.csv`, and scan parsing against synthetic fixtures (`tests/fixtures/make_fixtures.py`). No network is used.

## Layout

```
src/cfb_sharp_dog/   signal.py (rule + grading), stats.py, teams.py, dataset.py, backtest.py, scan.py, cli.py
data/games.csv       processed historical candidates
results/             backtest CSV/summaries and a sample scan
tests/               unit tests + synthetic fixtures
scripts/legacy_pipeline/   original data-building scripts (need the raw cache, not included)
```
