# ESPN Bowl Mania rules

Source: [research note of 2026-12-11](../research/2026-12-11-espn-bowl-mania-rules.md). ESPN's official rules text could not be read on that date, so most points come from a RotoBaller article or an ESPN press release.

What the note found, for the 2025-26 game:

- Confidence points run 1..N, each value used once. N was 46 in 2025-26 (blog source only). The 2024-25 game had 47 games (ESPN press release).
- Playoff games share the same 1..N pool as bowl games (blog source only).
- Picks lock per game at kickoff. ESPN labels this "Rolling". Picks and values on unlocked games can change after earlier games lock (blog source only).
- Not confirmed: tiebreakers, whether later playoff rounds are picked bracket-style, whether ESPN shows public pick shares, and group settings.

Effect on design: the rolling lock means the confidence values of the first games are fixed before later games are known. The pool optimizer must support re-optimizing the unlocked games during the season.

Next step: read the official rules in a logged-in browser. See [open questions](open-questions.md).
