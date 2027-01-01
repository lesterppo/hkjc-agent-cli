# HKJC (Classic 3-in-1) — keyless read-only public information

Agent skill for `bin/hkjc` in this repo. Any AI agent can use it as-is:
no API key, no account, no credentials.

## Purpose
Agent-native CLI over the **public, read-only** information surfaces behind
HKJC's Classic 3-in-1 app (Racing / Football / Mark Six) and eWin website:
race meetings, race cards, public pool odds, results/dividends, football
matches/odds/results, Mark Six draws. Examples write the CLI as `$HKJC`,
set once from the repo root with `HKJC=./bin/hkjc`.
App/system breakdown: [docs/BREAKDOWN.md](docs/BREAKDOWN.md);
method: [docs/METHOD.md](docs/METHOD.md). To continue *developing* this
CLI, read [AGENTS.md](AGENTS.md) first (boundaries, architecture,
breakage playbook).

**Hard scope:** no betting-account login, no bet placement, no eWallet/FPS/
payment, no account opening/management, no personal data. Those app parts
are deliberately absent — there is no flag that enables them.

## Tooling
```bash
$HKJC status                                        # reachable + active meeting + next fixture + Mark Six
$HKJC meetings                                      # current meeting + upcoming fixtures
$HKJC meetings --date 2027-01-01 --venue ST         # dated meeting (past/today) or fixture (future)
$HKJC card --date 2027-01-01 --venue ST --race 8    # race + runners
$HKJC odds --date 2027-01-01 --venue ST --race 1 --types WIN,PLA,QIN
$HKJC results --date 2027-01-01 --venue ST [--race 1]   # placings + exact dividends
$HKJC football [--date 2027-01-01] [--types HAD] [--limit 20]  # past date = results
$HKJC marksix [--last 5] [--type All|Normal|SnowBall]
```
Venues: `ST` Sha Tin, `HV` Happy Valley. Racing odds types:
WIN PLA QIN QPL CWA CWB CWC IWN FCT TCE TRI FF QTT DBL TBL DT TT SixUP
(max 6/call). Football types: HAD HHA HDC HIL FHL CHL CRS FTS TTG OOE FGS
AGS NGS HFT MSP NTS ENT (max 4/call; upstream errors above ~4).

**Output contract:** one minified JSON record per line on stdout;
diagnostics/errors as minified JSON on stderr. Exit codes: `0` ok ·
`1` upstream failure · `2` bad input. `--help` is plain text. Empty result
sets are valid (exit 0, no records, stderr note). Records carry a `type`
field (`status`, `meeting`, `fixture`, `race`, `runner`, `pool_odds`,
`race_result`, `football_match`, `football_result`, `marksix_draw`,
`marksix_next_derived`).

## How any agent uses it keylessly
1. `$HKJC status` first — confirms the public GraphQL surface is reachable
   and shows today's meeting, next fixture, latest/next Mark Six.
2. Racing: `meetings` → `card` (runners incl. standby rows, `status`
   distinguishes Ran/Standby; gear/form/rating/draw/weight included) →
   `odds` for live pools, `results` after racing. **Odds values are
   truncated upstream** (WIN 7.5); **dividends are exact HK$ per HK$10**
   (75.50) — quote dividends for settled races, odds only as live prices.
3. Football: `football` lists upcoming/in-play matches with odds (upstream
   ignores pagination, ~100 matches; `--limit` trims client-side, stderr
   note gives the true count). Past `--date` returns results with FT/HT
   scores.
4. Mark Six: `marksix` returns latest draw(s) with prizes
   (`winning_units` already divided by 10) plus a **derived** next-draw
   date (Tue/Thu/Sat schedule, `derived:true`). Snowball/estimated prize
   for the next draw is NOT exposed by the public op — verify on hkjc.com
   before quoting an estimate.

## Deliberately left out (account-bound)
- **No login / betting account** — no credentials accepted anywhere.
- **No bet placement, betslip, All Up builder, Quick Bet.**
- **No eWallet / FPS Instant EFT / funds transfer / bank-info updates.**
- **No account opening, password reset, mobile-number updates.**
- **No Racing Notes, Discover personalisation, offers, live streaming**
  (HKJC TV / Racing Touch PiP) — account- or media-bound.
- **No bypasses** — no certificate-pinning/root-detection circumvention,
  no geo/age-gate evasion, no dynamic instrumentation.

## Operating rules
1. Throttle: the CLI spaces its own requests ≥600 ms and caches 30 s
   (`HKJC_NO_CACHE=1` / `HKJC_CACHE_TTL` to control). Don't loop-poll odds;
   one call per question. A 429/403 is a hard stop for that surface.
2. `WHITELIST_ERROR` (exit 1) means HKJC rotated its frontend bundle and
   the embedded query document went stale — re-capture it from the current
   public frontend JS bundle, don't retry.
3. Future race cards aren't published until ~2 days before; `meetings
   --date <future>` answers from the fixture calendar (venue/session/race
   count only). A future `card` call fails upstream — that's expected.
4. Pool order upstream is not guaranteed; the CLI re-sorts by `--types`
   order. `sell_status: STOP_SELL` + `status: PAYOUT` = settled pool.
5. All times HKT (+08:00) as returned. Money is HKD.

## Provenance / licensing
- Endpoint `info.cld.hkjc.com/graphql/base/` is HKJC's public frontend API;
  it only accepts whitelisted query documents, effectively verbatim.
  `raceMeetings`/`resultMeetings`/`marksixResult` documents were
  reconstructed 2027-01-01 from HKJC's public JS bundle (functional strings
  the whitelist forces verbatim; no OSS licence — provenance noted in code).
- Racing-odds and football query documents are from
  `Bobosky2005/hkjc-api`, **MIT License, © 2025 Bobosky2005** — permission
  is granted to use/copy/modify/distribute with the copyright and
  permission notice included; software provided "as is" without warranty.
- Fixture calendar: `racing.hkjc.com` public HTML.
- This repo's own code and docs: MIT, see [LICENSE](LICENSE).
