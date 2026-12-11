# Open questions

Each entry has the date it was opened. Mark an entry closed with a date and a pointer. Do not delete it.

- 2026-12-11: S3 setup. Postponed by the owner on 2026-12-11. Code must stay ready to move to S3. See [data storage](data-storage.md).
- 2026-12-11: Official Bowl Mania rules. Tiebreakers, playoff pick timing, public pick shares, group settings. See [rules](espn-bowl-mania-rules.md).
- 2026-12-11: Data source research. Done on 2026-12-11 (PR #6). See [data source decisions](data-source-decisions.md).
- 2026-12-11: CFBD API key. Closed on 2026-12-11: the owner registered a key. See [data source decisions](data-source-decisions.md).
- 2026-12-11: The owner's pool. Size and settings drive the pool optimizer. Not asked yet.
- 2026-12-11: CFBD season ratings. The SP+, FPI and SRS endpoints take no week setting and give one value per team and season. These values may include bowl results. Not confirmed. This extends gap 4 in `docs/research/2026-12-11-data-sources.md`. See [CFBD API](cfbd-api.md).
- 2026-12-11: Null bowl names and the 2000 championship games. Many FBS postseason games before 2020 have a null `notes` field. The 2000 postseason has 3 conference championship games. On 2026-12-11, the agent proposed this rule to the owner: make `bowl_name` nullable, add an explicit exclusion list to the season config, and fail a check on any FBS postseason game before Dec 10 that is not excluded. Not decided yet. See [CFBD API](cfbd-api.md#raw-data-gaps-2026-12-11).
