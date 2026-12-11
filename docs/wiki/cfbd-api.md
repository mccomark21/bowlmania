# CFBD API

Findings from a probe of the CollegeFootballData (CFBD) API on 2026-12-11. The probe used the owner's free key. Each claim below is true as of 2026-12-11 unless it carries a later date.

## Tier and call budget (2026-12-11)

- The `/info` endpoint shows the Free tier: 1,000 calls a month. The count resets on 2027-01-01. The products are `cfb` and `cbb`.
- The `/info` call did not count against the budget.
- The Free tier does not include weather, scoreboard, adjusted metrics or GraphQL.
- The probe used 11 calls.

## Raw responses (2026-12-11)

- The probe cached the raw responses in the gitignored folder `local/cfbd-cache/`.
- Do not commit these files. The CFBD terms bar publishing API data as a standalone dataset.

## Postseason games (2026-12-11)

- 2026 postseason: 41 games from 2026-12-12 to 2027-01-03. 40 of them are FBS vs FBS.
- On 2026-12-11, all 41 games had lines. Only 4 games had the playoff flag on that date.
- The bowl name is in the `notes` field.
- 2024 postseason: 54 games. 46 are FBS vs FBS and 11 are playoff games.
- The 2024 lines came from DraftKings, Bovada and ESPN Bet. 48 of the 50 games with lines had an opening spread.

## Elo (2026-12-11)

- Each game row has `homePregameElo` and `awayPregameElo`.
- The Elo endpoint with `seasonType=regular` gave Ohio State 2099 for 2024. This value matched its pre-game Elo for its first bowl game on 2024-12-22. So this endpoint gives pre-bowl Elo.
- With `seasonType=postseason`, the same endpoint gave 2211. This is the value after the bowls.

## SP+, FPI and SRS (2026-12-11)

- These endpoints take no week setting. They give one value per team and season.
- The values may include bowl results. This is not confirmed. See [open questions](open-questions.md).

## Venues (2026-12-11)

- The venues endpoint gave 856 rows with latitude, longitude, dome and timezone.
- Elevation is often empty.

## Transfer portal (2026-12-11)

- `year=2026` gave 4,665 rows. The sample row was from January 2026.
- Moves from December 2026 may be filed under 2027. This was not checked.

## Backfill cost (2026-12-11)

- A full backfill needs about 6 calls per season: games, lines, SP+, FPI, SRS and Elo.
- For the seasons 2000 to 2026, this is about 160 calls. This is an estimate.
- Update 2026-12-11: the real backfill used more calls than this estimate, because of failed runs and reruns. See [backfill run](#backfill-run-2026-12-11).

## API key (2026-12-11)

- The owner's key is in the Windows user environment variable `CFBD_API_KEY`.
- A shell that started before the owner set the key does not see it. In that case, read the key from the user scope.
- Update 2026-12-11: other machine facts are in [dev environment](dev-environment.md).

## Build (2026-12-11)

- Issue #10 specified the build of the CFBD source.
- PR #12 added the CFBD source with a call budget guard (`mccomark21/bowlmania@bbeea88`). See [review lessons](review-lessons.md) for the blocker that review round 1 found.
- PR #14 added `ingest --download-only` (`mccomark21/bowlmania@d6a2a24`).
- PR #16 added a 2-second space between calls. On HTTP 429 the source stops and does not retry (`mccomark21/bowlmania@b1b9580`).
- PR #17 runs pyright as `uv run python -m pyright` (`mccomark21/bowlmania@7abb7fa`).

## Backfill run (2026-12-11)

1. The first `ingest --season 2000 --to 2026` stopped at 2000. All 28 FBS postseason games of 2000 have a null `notes` field.
2. A download-only run then got HTTP 429 at `/ratings/fpi?year=2007`. This happened after about 40 calls with no pause between them.
3. After the 429, `/info` also returned 429 for less than 10 minutes.
4. With 2-second spacing, one 30-second read timeout happened at season 2010. About 1 call was lost.
5. A rerun finished. It wrote 27 seasons, 6 raw files each, under `data/raw/cfbd/`. These files are not in git.

Facts from the run:

- The 429 call and the `/info` calls did not count against the monthly budget.
- CFBD does not state the burst limit.
- After the backfill, `/info` showed about 825 calls left. 73 calls were used before the last run. The last run used 102.

## Raw data gaps (2026-12-11)

An offline study of the raw files in `data/raw/cfbd/` found these gaps on 2026-12-11:

- FBS games with a null `notes` field: 18 to 32 a season in 2000–2009, and 2 to 10 a season in 2014–2019. There are none in 2010–2013 and 2020–2026.
- Conference championship games are in the postseason only in 2000. There are 3, on 2000-12-02 (ids 63740, 63741 and 63744).
- In all other seasons, the first FBS postseason game is on Dec 14 or later.
- The `conferenceGame` flag is wrong for many bowls before about 2016. For example, Utah v USC in 2001. So this flag cannot find championship games.
- `playoff` is null for non-playoff games.
- `classification` is never null.
- Lines exist from 2013.

See [open questions](open-questions.md) for the open rule on null bowl names.

Related: [data source decisions](data-source-decisions.md), [open questions](open-questions.md).
