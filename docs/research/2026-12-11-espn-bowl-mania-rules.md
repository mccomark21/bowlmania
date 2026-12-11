# ESPN Capital One Bowl Mania: rules findings (2025-26 season)

Research date: 2026-12-11. Time limit: 5 minutes.

## Source limits

- ESPN's game pages (fantasy.espn.com) render with JavaScript. WebFetch got only a small part of the text.
- The "Official Rules" document that the ESPN pages link to was not found. `.../college-bowl-mania-2025/rules` returned HTTP 404.
- No ESPN FAQ or help page for Bowl Mania was found.
- Because of this, most answers below come from a third-party blog (RotoBaller) or a press release. They are not confirmed from ESPN's rules text.

Sources used:

- S1: ESPN How to Play page, 2025: https://fantasy.espn.com/games/college-football-bowl-mania-2025/howtoplay
- S2: RotoBaller, "ESPN Capital One Bowl Mania Picks 2025": https://www.rotoballer.com/college-football-predictions-espn-capital-one-bowl-mania-picks-2025/1775890
- S3: ESPN Press Room, December 9, 2024 (2024-25 season): https://espnpressroom.com/press-release/first-ever-espn-college-football-bracket-game-college-football-playoff-bracket-challenge-presented-by-att/
- S4: FanSided, bowl confidence pool article (search-result snippet only, page not read): https://fansided.com/ncaaf/bowl-confidence-pool-picks-for-people-who-haven-t-watched-a-snap-since-october

## Game modes (context)

ESPN runs three contests: Standard, Spread, and Confidence. Standard gives 10 points for each correct pick (S3). Each mode has a $20,000 grand prize. A perfect entry can win up to $1,000,000 (S1, S3). Maximum entries: 3 (S1). Event dates 2025-26: 12/13/2025 to 01/19/2026 (S1).

## 1. Scoring and tiebreakers

- Confidence points: 1..N, with N = number of games. Each value is used once. For 2025-26, RotoBaller says "assign a point value ... from 1 to 46" for "all 46 bowl and playoff games" (S2). A correct pick earns the points of that game. **Partly confirmed: blog source, not ESPN rules text.**
- Tiebreakers: **NOT CONFIRMED.** No source found states the Bowl Mania tiebreaker. Do not assume a championship-game total-points tiebreaker.

## 2. College Football Playoff games

- Included: yes, per S2 ("46 bowl and playoff games") and S4 (snippet: ESPN includes every CFP game in the confidence pool). **Blog sources only.**
- Pick timing: S2 says "we have more playoff games without set matchups yet" and that you "can still move games around with others that haven't locked yet". This suggests that a player assigns a confidence value to each playoff game slot at entry, and the matchup fills in later. **NOT CONFIRMED** whether picks for a later round are bracket-style (pick a team before the matchup is known) or made per game when the teams are set.
- Confidence values for playoff games: they appear to share the same 1..N pool as bowl games (S2). **Blog source only.**

## 3. Lock times

- Per game at kickoff. S1 (ESPN) lists game locking as "Rolling". S2 says "each game locks at kickoff". **Confirmed by ESPN label "Rolling" plus blog text.**

## 4. Changes after the first game starts

- Picks and confidence values for games that are not locked can change. A player can swap confidence values among unlocked games (S2). Locked games cannot change. **Blog source only, consistent with "Rolling" lock in S1.**

## 5. Public pick distribution and average confidence

- **NOT CONFIRMED.** No source found describes a "% picked" display or an average-confidence display for Bowl Mania, or when it becomes visible. The data may exist inside the logged-in game UI, but this research did not verify that.

## 6. Private group rules and settings

- **NOT CONFIRMED.** Group pages exist (for example https://fantasy.espn.com/games/college-football-bowl-mania-2023/groups), but no source found describes manager settings, such as a choice of scoring mode or a custom scoring rule.

## 7. Number of games in the most recent Bowl Mania

- 2025-26: 46 bowl and playoff games, per S2 (blog). **Not confirmed from ESPN.**
- 2024-25: 47 games, per the ESPN press release of December 9, 2024 (S3: "picking all 47 bowl games correctly"). The release says the game covers every FBS bowl game plus the FCS Celebration Bowl.
- Conflict: the counts differ between seasons. The 2026-27 game starts after this research date and its count was not found.

## Next step to close the gaps

Open the 2025-26 game in a logged-in browser and read the "Official Rules" link. This is the most likely place for the tiebreaker, the CFP pick rules, and the group settings.
