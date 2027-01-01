# Fixtures — trimmed real sample outputs

Captured 2027-01-01 evening HKT from the live CLI, then trimmed
(fewer runners/odds/placings) to stay small. Public racing/football/
Mark Six data only; no account or personal data. Values will age —
these are shape references for offline development and tests, not
current information.

| File | Command | Contents |
|---|---|---|
| `status.jsonl` | `./bin/hkjc status` | 1 `status` record (nested meeting/fixture/Mark Six) |
| `meetings.jsonl` | `./bin/hkjc meetings --date 2027-01-01 --venue ST` | 1 `meeting` record |
| `card.jsonl` | `./bin/hkjc card --date 2027-01-01 --venue ST --race 8` | `race` + first 2 `runner` records |
| `odds.jsonl` | `./bin/hkjc odds --date 2027-01-01 --venue ST --race 1 --types WIN` | 1 `pool_odds`, odds list trimmed to 3 |
| `results.jsonl` | `./bin/hkjc results --date 2027-01-01 --venue ST --race 1` | 1 `race_result`, placings/dividends trimmed |
| `football.jsonl` | `./bin/hkjc football --limit 2` | first `football_match` record |
| `marksix.jsonl` | `./bin/hkjc marksix --last 1` | `marksix_next_derived` + `marksix_draw` |

Regenerate by running the command and trimming long lists; keep every
line valid minified JSON with its `type` field. `tests/` validates
these files offline.
