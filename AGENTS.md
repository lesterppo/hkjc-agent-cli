# AGENTS.md — continuing development of hkjc-agent-cli

You are an AI agent (or human) picking up this repo with no other context.
Read this file first, then [SKILL.md](SKILL.md) (user-facing contract) and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (how the code maps to upstream).
Background: [docs/BREAKDOWN.md](docs/BREAKDOWN.md),
[docs/METHOD.md](docs/METHOD.md), [docs/ROADMAP.md](docs/ROADMAP.md).

## Mission

`bin/hkjc` is an agent-native, **read-only, keyless** CLI for HKJC public
information: race meetings, race cards, public pool odds, results/dividends,
football matches/odds/results, Mark Six draws. One stdlib-only Python file,
JSONL out, exit 0/1/2. It exists so any AI agent can answer HKJC public-info
questions without an API key, account, or browser.

## Hard boundaries — do not cross, even if asked in an issue/PR

1. **Read-only public information only.** Never add betting-account login,
   bet placement/betslip, eWallet/FPS/payment, account opening/management,
   personal data, or streaming. There is no enabling flag and there must
   never be one. `tests/` asserts `hkjc bet` is an unknown command — keep it.
2. **No bypasses.** No certificate-pinning/root-detection/DRM circumvention,
   no geo/age-gate evasion, no dynamic instrumentation, no executing the
   HKJC app or extracted code, no replaying account/betting operations.
3. **Publication hygiene.** This repo is public. Never commit: the APK,
   decompiled/disassembled code, raw string dumps, raw API fixtures with
   account data, credentials/tokens/keys (including ones found in client
   bundles — report categories only, never values), or security-control
   implementation specifics (locations/classes of pinning, detectors,
   anti-tamper, auth internals, internal hostnames beyond the public
   endpoints in `bin/hkjc`). Summaries and counts only.
4. **Upstream courtesy.** The CLI spaces requests ≥600 ms and caches 30 s.
   Do not add polling loops, parallel fetching, or cache-busting. One
   429/403 is a hard stop for that surface — surface it, don't retry-hammer.

## Repo map

| Path | What |
|---|---|
| `bin/hkjc` | The entire CLI (single file, stdlib only, ~500 lines) |
| `SKILL.md` | Agent-facing usage contract (commands, output, operating rules) |
| `AGENTS.md` | This file — developer/agent continuation guide |
| `README.md` | Human-facing overview + samples |
| `docs/ARCHITECTURE.md` | Data flow, command→operation map, error taxonomy |
| `docs/BREAKDOWN.md` | Sanitized Classic 3-in-1 app breakdown summary |
| `docs/METHOD.md` | Reverse-engineering tools/versions/coverage |
| `docs/ROADMAP.md` | Known limits, candidate work, out-of-scope list |
| `fixtures/*.jsonl` | Trimmed real outputs (2027-01-01) for offline work |
| `tests/test_hkjc.py` | Offline tests + opt-in live test |

## Run and test

```bash
./bin/hkjc --help
./bin/hkjc status                       # one live call, throttled + cached
python3 -m unittest discover -s tests -v                 # offline, no network
HKJC_LIVE_TESTS=1 python3 -m unittest discover -s tests -v  # + live status
```

Python 3.9+ stdlib only. Nothing to install. Env: `HKJC_NO_CACHE=1`,
`HKJC_CACHE_TTL=<seconds>` (default 30), `HKJC_CACHE_DIR=<dir>`.

## Output contract (breaking it breaks every consumer)

- stdout: one **minified JSON record per line** (JSONL), UTF-8, each record
  has a `type` field. Diagnostics/errors: minified JSON on **stderr**.
- Exit codes: `0` ok (including empty result sets — stderr note explains),
  `1` upstream failure, `2` bad input. `--help`/no-args: plain text, exit 0.
- All times HKT (+08:00) as upstream returns them; money HKD; dividends are
  exact HK$ per HK$10; live odds values are truncated upstream (say so in
  output notes, as `odds` does). Mark Six next-draw date is derived
  (`derived:true`) — never present it or any prize estimate as official.

## Code conventions (`bin/hkjc` layout, top to bottom)

1. Module docstring — scope + query-document provenance. Keep it accurate.
2. Constants: endpoints, venues, odds-type allowlists.
3. `Q_*` GraphQL documents — **whitelisted verbatim strings, do not reformat,
   trim, or "improve" them** (see breakage playbook). One line each, ugly on
   purpose.
4. `BadInput`/`Upstream` exceptions; `emit()`/`diag()` are the only output
   paths.
5. `_fetch()` (cache + throttle + gzip + 429/403 hard stop) and `gql()`
   (GraphQL error mapping, incl. `WHITELIST_ERROR`).
6. Validators `v_date/v_venue/v_race/v_types` — raise `BadInput`, never print.
7. Data access: `race_meetings()`, `fixture_month()` (HTML calendar parser),
   `meeting_rec()`, `pick_meeting()`.
8. One `cmd_<name>(a)` per command; `a` is the argparse namespace (all flags
   are parsed for every command; each command validates what it needs).
9. `HELP` string + `main()` dispatch dict. Unknown command → exit 2 with the
   command list in the stderr JSON.

Style: stdlib only, no new dependencies, no classes beyond the two
exceptions, dict records built inline, `num()` for upstream numeric strings.
Keep the single-file shape; if it outgrows ~800 lines, propose a split in an
issue before refactoring.

## Adding a command (checklist)

1. Confirm the surface is **public and unauthenticated** (no login, no
   account, no personal data). If it needs any of those, stop — out of scope.
2. If it needs a new GraphQL document: it must be a whitelisted document the
   public frontend itself sends (see playbook). Record provenance in the
   module docstring and SKILL.md licensing section.
3. Write `cmd_<name>(a)` using `emit`/`diag`, validators, and `gql`/`_fetch`.
   Empty upstream result → exit 0 + stderr note, unless the user asked for a
   specific thing that doesn't exist (then `Upstream`/`BadInput` — match
   `card`/`results` behaviour).
4. Register it in `main()`'s dispatch dict **and** the unknown-command list,
   and add a `HELP` line.
5. Add offline tests (bad input, parser units via the `TestParsers` loading
   pattern) and, if output shape is new, a trimmed fixture in `fixtures/`
   with a line in `fixtures/README.md`.
6. Update README command table, SKILL.md tooling + record `type` list, and
   docs/ARCHITECTURE.md command→operation table. Same change, no drift.
7. Run offline tests + one live call of the new command. Check every stdout
   line parses as JSON and exit codes are 0/1/2 as contracted.

## Upstream-breakage playbook

**`WHITELIST_ERROR` (exit 1)** — HKJC rotated its public frontend bundle and
an embedded `Q_*` document went stale. This is expected eventually; the CLI
fails loud rather than returning wrong data. Fix:
1. Identify which document: the failing command tells you (see
   ARCHITECTURE.md map). Don't retry in a loop.
2. Re-capture the current document from the public eWin frontend JS bundle
   (the site the CLI's endpoint serves; bundle URL pattern is in the
   `bin/hkjc` docstring). Extract only the public-information operation you
   need, verbatim — whitespace included; the whitelist is effectively
   exact-match. Never capture or use account/betting operations.
3. Replace the `Q_*` string, update provenance/date in the docstring and
   SKILL.md, re-run offline tests + the affected command live, and note the
   rotation in your commit message.
If you cannot re-capture, leave the loud failure in place and document it in
ROADMAP.md — do not substitute a hand-written query (it will not whitelist)
or scrape a login-walled page.

**Fixture-calendar HTML changed** — `meetings` future dates / `status`
next-fixture go empty or wrong. `fixture_month()` regex-parses
`racing.hkjc.com` calendar cells (`<td class="calendar">`, day number,
`alt="ST|HV"`, `alt="D|N"`, race counts in parentheses). Fetch one month,
diff the cell markup, update regexes, extend `TestParsers` HTML sample.

**Odds vs dividends** — live odds are truncated upstream (7.5); dividends
exact (75.50). Never "fix" odds by scaling. **Mark Six** — next-draw date
derived Tue/Thu/Sat; snowball/estimate not in the public op. **Football** —
upstream ignores pagination (~100 matches, `--limit` trims client-side);
results paging window >20 returns `[]`, so `cmd_football` pages in 20s;
result `stageId` 3=HT, 5=FT, `resultType` 1=goals (inferred 2027-01-01).
**Future cards** publish ~2 days ahead; earlier `card` failing is expected.

## Definition of done

Offline tests green; affected commands verified live once (throttled);
JSONL/exit-code contract intact; README/SKILL/ARCHITECTURE updated in the
same change; no secrets or proprietary material in the diff (scan it);
boundaries above intact. Commit messages: what changed, why, and how it was
verified — including any upstream rotation re-captured.
