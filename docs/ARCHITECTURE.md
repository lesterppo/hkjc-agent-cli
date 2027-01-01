# Architecture — how bin/hkjc maps to HKJC public surfaces

Single file, stdlib-only Python 3. No build step, no dependencies, no
credentials. Companion docs: [../AGENTS.md](../AGENTS.md) (continuation
guide + boundaries), [../SKILL.md](../SKILL.md) (usage contract).

## Data flow

```
agent / human
   │  ./bin/hkjc <command> [flags]
   ▼
main() ── argparse (all flags, every command) ── dispatch dict
   │
   ▼
cmd_<name>(a) ── validators (v_date/v_venue/v_race/v_types → BadInput)
   │
   ├─ gql(Q_*, variables) ──► POST https://info.cld.hkjc.com/graphql/base/
   │                            (auth-free; whitelisted documents only)
   └─ fixture_month() ──────► GET  https://racing.hkjc.com/.../fixture?calyear=&calmonth=
                                (HTML calendar, regex-parsed)
   │        both via _fetch(): 30 s disk cache → ≥600 ms throttle → gzip
   ▼
emit(record)  → stdout, one minified JSON object per line, each with "type"
diag(obj)     → stderr, minified JSON (notes and errors)
exit 0 ok · 1 Upstream · 2 BadInput      (--help: plain text, exit 0)
```

Note the app/CLI split: the Classic 3-in-1 app does **not** use this
GraphQL endpoint (see [BREAKDOWN.md](BREAKDOWN.md)); it belongs to HKJC's
public eWin website frontend. The CLI wraps the public web surfaces that
carry the same public information.

## Command → upstream operation map

| Command | Upstream | Document / source | Variables | Emits (`type`) |
|---|---|---|---|---|
| `status` | GraphQL + HTML + GraphQL | `Q_RACE_MEETINGS`, fixture calendar, `Q_MARKSIX` | `{}`; next month; `lastNDraw=1` | `status` (nested active meeting, next fixture, latest/next Mark Six) |
| `meetings` | GraphQL, or HTML if future date | `Q_RACE_MEETINGS` / fixture calendar | `date`, `venueCode` | `meeting`, `fixture` |
| `card` | GraphQL | `Q_RACE_MEETINGS` (runners included) | `date`, `venueCode` | `race`, then one `runner` per runner |
| `odds` | GraphQL ×2 | `Q_RACING_ODDS`, then `Q_RACING_POOLS` for investment | `date`, `venueCode`, `oddsTypes`, `raceNo` | `pool_odds` per pool |
| `results` | GraphQL ×2 | `Q_RACE_MEETINGS` (placings) + `Q_RESULT_MEETINGS` (dividends) | `date`, `venueCode`; fixed dividend pool list | `race_result` per race |
| `football` | GraphQL | `Q_MATCH_LIST` (upcoming/in-play) or `Q_MATCH_RESULTS` (past date) | types/date; results paged in windows of 20 | `football_match` / `football_result` |
| `marksix` | GraphQL | `Q_MARKSIX` | `lastNDraw`, `drawType` | `marksix_next_derived`, then `marksix_draw` per draw |

## GraphQL document inventory

All documents live as `Q_*` constants near the top of `bin/hkjc`. They are
**whitelisted verbatim**: the endpoint rejects hand-written or reformatted
queries with `WHITELIST_ERROR`. Do not reformat them. Provenance/licensing:
module docstring in `bin/hkjc` and SKILL.md.

| Constant | Operation | Purpose |
|---|---|---|
| `Q_RACE_MEETINGS` | `raceMeetings` | Meetings, races, runners, pool status/investment |
| `Q_RACING_ODDS` | `racing` | Pool odds nodes for one race |
| `Q_RACING_POOLS` | `racing` | Pool investment/status for one race |
| `Q_RESULT_MEETINGS` | `resultMeetings` | Official dividends per pool/leg |
| `Q_MATCH_LIST` | `matchList` | Football matches + pool lines/odds |
| `Q_MATCH_RESULTS` | `matchResults` | Football results (FT/HT) by date |
| `Q_MARKSIX` | `marksixResult` | Mark Six draws, prizes, jackpot |

Request shape: `POST {"query": <document>, "variables": {...}}` with
browser-like `Origin`/`Referer` headers for the public frontend. Response:
`{"data": {...}}` or `{"errors": [{"message": ...}]}`; `gql()` maps errors
to `Upstream`, with a dedicated `WHITELIST_ERROR` message.

## Parsing notes (hard-won; don't relearn them)

- Upstream numerics arrive as strings; `num()` converts, preserving
  non-numeric values. Odds are truncated upstream, dividends exact.
- Pool order upstream is not guaranteed; `cmd_odds` re-sorts by requested
  `--types` order. Max 6 racing types / 4 football types per call (upstream
  errors above that).
- `results` placings come from runners' `finalPosition`; dividends are
  joined by pool leg race numbers. Dividend unit: HK$ per HK$10.
- Football results: page window >20 returns `[]` (page in 20s);
  `resultType` 1 = goals timeline, `stageId` 3 = half-time, 5 = full-time
  (inferred 2027-01-01). Match list ignores pagination (~100 returned);
  `--limit` trims client-side and the stderr note reports the true count.
- Mark Six `winning_units` is upstream `winningUnit / 10`. Next-draw date
  is derived (Tue/Thu/Sat after latest draw, not before today) and flagged
  `derived:true`; snowball/estimate is not exposed by the public op.
- Fixture calendar: regex over `<td class="calendar">` cells — day number,
  `alt="ST|HV"`, `alt="D|N"` session, parenthesised race counts summed.
  Future `meetings` answers from this; future `card` fails until the card
  publishes (~2 days ahead). `status` next-fixture is strictly after today.
- Runners include standby rows; `status` distinguishes Ran/Standby.

## Cache and throttle

`_fetch()` caches response text on disk (`~/.cache/hkjc/` or
`HKJC_CACHE_DIR`), keyed by URL+body hash, TTL `HKJC_CACHE_TTL` seconds
(default 30; `HKJC_NO_CACHE=1` disables). Network requests are spaced
≥600 ms within a process. There is no retry logic by design: 429/403 and
other failures surface immediately as exit 1.

## Error taxonomy

| Exit | Raised as | Meaning | Examples |
|---|---|---|---|
| 0 | — | Success, incl. empty result set (stderr note) | Non-raceday `meetings --date`, no pools yet |
| 1 | `Upstream` | HKJC surface failed/changed | `WHITELIST_ERROR`, HTTP 429/403/5xx, non-JSON, meeting not found for `card`/`results` |
| 2 | `BadInput` | Caller error | Bad date/venue/race/type, unknown command, race not in meeting |

Stderr error shape: `{"error": "...", "kind": "bad_input"|"upstream"}`.
Unknown command also lists valid `commands`. Notes (non-error) use
`{"note": "...", ...}` and accompany exit 0.
