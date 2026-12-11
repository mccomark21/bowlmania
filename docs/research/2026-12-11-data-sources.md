# Data sources for bowl predictions

Research date: 2026-12-11. Time limit: 20 minutes.

Question: which sources can fill the draft canonical tables in `src/bowlmania/schema.py`
(`games`, `lines`, `ratings`, `results`, `pick_shares`)? For each source, this note records
coverage, access, cost, terms, Python client and reliability.

Labels:

- **Confirmed**: a primary page or a live request on 2026-12-11 showed the fact.
- **Not confirmed**: the fact comes from a secondary source, or no source showed it.

## Summary

- CollegeFootballData.com (CFBD) fills games, results, lines (2013 on), ratings and most bowl signals with one free key.
- ESPN's undocumented "gambit" API returns Bowl Mania pick counts and pick shares for 2020 to 2026. Disney's terms forbid automated access. The owner must decide whether to use it.
- No free source found gives bowl lines for 2000 to 2012, or structured opt-out data for any year.

## 1. Sources

### 1.1 CollegeFootballData.com (CFBD)

| Item | Finding |
| --- | --- |
| Coverage | Games and results 1869 to now. Betting lines 2013 to now ("provider and field coverage varies by game"). SP ratings 1970 on. FPI 2005 on ("third-party data"). Elo 1890 on. SRS 1897 on. Transfer portal 2021 on. Coaches 1886 on. Returning production 2014 on. Team talent 2015 on. Weather 2001 on. Confirmed: [data availability](https://api.collegefootballdata.com/data-availability.md), verified by CFBD on 2026-09-03. |
| Line fields | `provider`, `spread`, `spread_open`, `over_under`, `over_under_open`, `home_moneyline`, `away_moneyline`. Confirmed: [GameLine.md](https://raw.githubusercontent.com/CFBD/cfbd-python/main/docs/GameLine.md). |
| Venue fields | `latitude`, `longitude`, `elevation`, `timezone`, `dome` and more. Confirmed: [Venue.md](https://raw.githubusercontent.com/CFBD/cfbd-python/main/docs/Venue.md). The data-availability page does not list venues, so the year range is not confirmed. |
| Access | REST API with a Bearer key. Confirmed: [cfbd-python README](https://github.com/CFBD/cfbd-python). |
| Key and cost | Free key, 1,000 calls a month. Paid tiers from $1 a month (5,000 calls) to $30 a month (500,000 calls). Confirmed: [API tiers](https://collegefootballdata.com/api-tiers), [key page](https://collegefootballdata.com/key). |
| Terms | Commercial use is permitted. You may not "sell, sublicense, publish, or provide API Data as a standalone dataset or bulk download." Attribution "is appreciated but not required." Confirmed: [terms](https://collegefootballdata.com/terms). |
| Commit derived data? | Not raw tables. A committed parquet of CFBD games or lines can be read as a "standalone dataset". Model outputs, features in backtest results and summary numbers are ordinary use. This reading of the terms is ours, not CFBD's. |
| Python client | `cfbd` 5.34.2, MIT license, needs Python 3.11 or later. Confirmed: [PyPI JSON](https://pypi.org/pypi/cfbd/json), [README](https://github.com/CFBD/cfbd-python). |
| Reliability | Widely used by the CFB analytics community. FPI is third-party data inside CFBD. Not confirmed: whether the SP+ and FPI values are pre-bowl or end-of-season. If they include bowl results, a backtest leaks the answer. |

### 1.2 SportsDataverse (cfbfastR-data, `sportsdataverse` Python package)

| Item | Finding |
| --- | --- |
| Coverage | Schedules, rosters, team info, player stats, betting folder, play-by-play. Legacy play-by-play covers 2002 to 2021 and is frozen. Season ranges of the other folders are not stated. Confirmed: [cfbfastR-data](https://github.com/sportsdataverse/cfbfastR-data). |
| Access | File download from GitHub (CSV, parquet, RDS). No key. |
| Terms | CC BY 4.0 for SportsDataverse's rights only. The license "does not cover betting lines or odds" and does not override a provider's terms. Most data derives from CFBD. Confirmed: same page. |
| Python client | `sportsdataverse` 0.1.4 on PyPI, license field empty. Confirmed: [PyPI JSON](https://pypi.org/pypi/sportsdataverse/json). Not confirmed: whether it is maintained. |
| Reliability | A mirror of CFBD and ESPN. Use as a fallback for games and results, not as a primary. |

### 1.3 The Odds API

| Item | Finding |
| --- | --- |
| Coverage | Live odds for `americanfootball_ncaaf`. Historical NCAAF odds from 2020-06-06, in 10-minute snapshots (5-minute from September 2022). Markets `h2h`, `spreads`, `totals`. Confirmed: [historical data page](https://the-odds-api.com/historical-odds-data/), [v4 guide](https://the-odds-api.com/liveapi/guides/v4/). |
| Cost | Free plan: 500 credits a month, no historical data. Historical data needs a paid plan, from $30 a month (20,000 credits). One historical request costs 10 credits per region per market. Confirmed: [home page pricing](https://the-odds-api.com/), [v4 guide](https://the-odds-api.com/liveapi/guides/v4/). |
| Terms | Storing data "indefinitely" is permitted. Do not "resell, repackage, or redistribute our data as a standalone data product." Confirmed: [terms](https://the-odds-api.com/terms-and-conditions.html). |
| Commit derived data? | Not raw odds tables. Same reading as CFBD. |
| Python client | No official client found. The API is plain REST and JSON. |
| Reliability | Snapshots let us pick the line at kickoff, which is a true closing line. Not confirmed: which bookmakers carry bowl games. |

### 1.4 ESPN gambit API (Bowl Mania challenge data)

| Item | Finding |
| --- | --- |
| Endpoint | `https://gambit-api.fantasy.espn.com/apis/v1/challenges/college-football-bowl-mania-<year>`. `.../challenges/bowlmania` returned the 2026 challenge. Undocumented. Confirmed by live request on 2026-12-11. |
| Coverage | 2020: 26 games, scoring formats 1 and 2. 2021: 44 games. 2022 and 2023: 43 games. 2024: 47 games. 2025: 46 games. 2026: 47 games. 2021 to 2026 have scoring formats 1, 2 and 3. The 2018 and 2019 keys returned HTTP 404. Confirmed by live request. |
| Fields | Each game ("proposition") has `lockDate`, `spread`, `correctOutcomes` and an ESPN event ID. Each team ("outcome") has a `BETTING_LINE` mapping and `choiceCounters`. Each counter has `count`, `percentage` and `scoringFormatId`. Example, 2025 Myrtle Beach Bowl, Kennesaw State: format 1 had 297,248 picks (0.597), format 3 had 46,048 picks (0.588). Confirmed by live request. |
| Gaps | Not confirmed: which `scoringFormatId` is the Confidence game. ESPN runs Standard, Spread and Confidence modes ([rules note](2026-12-11-espn-bowl-mania-rules.md)), so 3 formats is consistent, but no field names them. We found no mean-confidence field. The `mean_confidence` column of `pick_shares` has no source. Pre-2020 seasons may use a different key. |
| Access | Public JSON, no key, no login. |
| Terms | Disney's terms bar access "using a robot, spider, script, or other automated means", "data mining or web scraping", and any right "to reproduce, distribute ... or transform" the content. Confirmed: [Disney terms of use](https://disneytermsofuse.com/english/). |
| Commit derived data? | No. Do not commit raw or derived pick shares. |
| Python client | None. |
| Reliability | The counts come from ESPN's own game, so they are the exact target. The endpoint is undocumented and can change or close without notice. |

### 1.5 ESPN public site API (scoreboard, odds, FPI)

ESPN also serves scores, odds and FPI through undocumented JSON endpoints. The same Disney
terms apply. We did not test these endpoints in this session. Not confirmed: coverage and fields.
CFBD already carries FPI (2005 on), so this source adds little.

### 1.6 Sports Reference (College Football Reference)

| Item | Finding |
| --- | --- |
| Coverage | Bowl results pages by year. Not confirmed: the page returned HTTP 403 to our fetch. |
| Terms | No automated access "without our express written permission". "For some of our datasets, our licenses completely preclude any redistribution of the data." Confirmed: [data use page](https://www.sports-reference.com/data_use.html). |
| Use | Manual spot checks only. Do not scrape. |

### 1.7 Massey Ratings and Sagarin

Massey's comparison page returned HTTP 403 to our fetch ([compare page](https://masseyratings.com/cf/compare.htm)). We did not read Sagarin pages. Not confirmed: archive depth, file formats and terms for both. CFBD SP+, FPI, Elo and SRS cover the need without them.

### 1.8 Opt-out, injury and coaching-change trackers

Media sites publish a list each season. Examples:

- Sports Betting Dime, 2026 tracker: <https://www.sportsbettingdime.com/news/college-football/2026-bowl-opt-out-tracker-players-injuries/>. Earlier seasons exist, for example 2021: <https://www.sportsbettingdime.com/news/college-football/2021-college-football-bowl-game-opt-out-tracker-see-all-players-sitting-out>.
- Action Network, 2025 tracker of opt-outs, portal moves, coaching changes and injuries: <https://www.actionnetwork.com/ncaaf/2025-college-football-bowl-news-updates-opt-outs-transfer-portal-coaching-changes-injuries-tracker>.
- NBC Sports, 2022 tracker: <https://www.nbcsports.com/betting/college-football/news/article-odds-and-ends-2022-college-football-bowl-opt-out-tracker>.

These are prose articles, not data. We found no structured or official source. Not confirmed: their terms.
Building an opt-out table needs manual entry for each season.

### 1.9 Pick-share proxies

If the owner rejects the ESPN gambit API, these proxies remain:

- Articles that quote ESPN pick percentages, for example TheLines 2024 ([article](https://www.thelines.com/college-football-bowl-confidence-pool-cheat-sheet-strategy-contrarian-picks-cfp-playoff-2024/)). The data is partial and the source is still ESPN.
- TeamRankings Pool Genius publishes pick-popularity data for bowl pools ([strategy page](https://poolgenius.teamrankings.com/college-bowl-pool-picks/articles/bowl-picks-strategy-advice-help/)). Not confirmed: price, coverage and terms.
- A model of pick share from public inputs: the betting favorite, the spread, team brand and AP rank. This needs some true shares to fit.

## 2. Recommendation

| Need | Primary | Fallback | Schema tables |
| --- | --- | --- | --- |
| 1. Bowl and CFP games and results, 2000 on | CFBD games endpoint, `season_type=postseason` | SportsDataverse files | `games`, `results` |
| 2. Lines, historical | CFBD lines (2013 on, includes open and close) | The Odds API historical, paid (2020 on) | `lines` |
| 2. Lines, live | The Odds API free plan (500 credits) | CFBD lines, ESPN gambit `spread` | `lines` |
| 3. Ratings | CFBD SP+, FPI, Elo, SRS | ESPN FPI by hand | `ratings` |
| 4. Bowl signals | CFBD portal, coaches, venues (distance) | Media opt-out trackers, entered by hand | none yet |
| 5. Pick shares | ESPN gambit API, kept local only | Pool Genius or article quotes | `pick_shares` |

## 3. Gaps that no source fills

1. Bowl lines for 2000 to 2012. CFBD starts in 2013. The Odds API starts in 2020. We found no free archive.
2. Structured opt-out and injury data for any season.
3. ESPN pick shares before 2020, and the mean confidence per team in any season.
4. Pre-bowl rating snapshots. The `ratings` table has one row per season and team. If a source gives end-of-season values that include bowl results, backtests leak. We did not confirm which kind CFBD gives.

## 4. Effects on the draft schema

- `lines` needs a column for the line time or type (open or close). CFBD gives both on one row.
- `ratings` may need an `as_of` date, to keep pre-bowl values apart from final values.
- `pick_shares.mean_confidence` has no known source. Keep it nullable or remove it.
- `pick_shares` needs a scoring-format column or a filter, because ESPN gives one share per format.
- `games` has no venue. Distance travelled needs the venue ID or its coordinates.
- Team names differ between CFBD, The Odds API and ESPN. A team-name map is needed. ESPN gives numeric team IDs, and CFBD gives its own IDs.

## 5. Decisions for the owner

1. Register a free CFBD key. Store it outside git, for example in an environment variable.
2. Decide whether to use the ESPN gambit API, given that Disney's terms forbid automated access.
3. Decide whether to pay for The Odds API ($30 a month or more) for 2020 to 2025 closing lines. CFBD may already be enough.
4. Decide whether to enter opt-out data by hand, or to drop that signal for now.
5. Decide whether backtests start in 2013 (lines exist) or 2000 (no lines before 2013).
