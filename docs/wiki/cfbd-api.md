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

## API key (2026-12-11)

- The owner's key is in the Windows user environment variable `CFBD_API_KEY`.
- A shell that started before the owner set the key does not see it. In that case, read the key from the user scope.

## Build (2026-12-11)

- Issue #10 specified the build of the CFBD source.

Related: [data source decisions](data-source-decisions.md), [open questions](open-questions.md).
