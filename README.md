# hkjc-agent-cli

Agent-native, **read-only** CLI for Hong Kong Jockey Club public information:
race meetings, race cards, public pool odds, results/dividends, football
matches/odds/results, and Mark Six draws — plus a sanitized breakdown of the
HKJC Classic 3-in-1 Android app that motivated it.

> **Unofficial.** Not affiliated with, endorsed by, or connected to the Hong
> Kong Jockey Club. No betting-account login, no bet placement, no payment or
> account operations exist in this tool, and there is no flag that enables
> them. It only reads public information surfaces. You must be 18+ to bet
> with HKJC; this tool does not bet.

## Why agent-native

- **Keyless**: no API key, no account, no credentials anywhere.
- **Stdlib-only Python 3**: one file, `bin/hkjc`, nothing to install.
- **JSONL contract**: one minified JSON record per line on stdout,
  diagnostics as minified JSON on stderr. Exit codes: `0` ok ·
  `1` upstream failure · `2` bad input. `--help` is plain text.
- **Polite by default**: requests spaced ≥600 ms, 30 s cache
  (`HKJC_NO_CACHE=1` / `HKJC_CACHE_TTL` to control).

## Usage

```bash
git clone https://github.com/lesterppo/hkjc-agent-cli.git
cd hkjc-agent-cli
./bin/hkjc status
./bin/hkjc meetings
./bin/hkjc meetings --date 2027-01-01 --venue ST
./bin/hkjc card    --date 2027-01-01 --venue ST --race 8
./bin/hkjc odds    --date 2027-01-01 --venue ST --race 1 --types WIN,PLA,QIN
./bin/hkjc results --date 2027-01-01 --venue ST --race 1
./bin/hkjc football --limit 5
./bin/hkjc marksix --last 3
```

| Command | What it returns |
|---|---|
| `status` | Reachability, active meeting, next fixture, latest/next Mark Six |
| `meetings [--date] [--venue ST\|HV]` | Current meeting + upcoming fixtures, or a dated meeting/fixture |
| `card --date --venue --race N` | Race metadata + runners (horse/jockey/trainer/draw/weight/rating/gear/form) |
| `odds --date --venue --race N [--types …]` | Public pool odds + pool investment, with `last_update` |
| `results --date --venue [--race N]` | Placings + exact dividends (HK$ per HK$10) |
| `football [--date] [--types HAD] [--limit N]` | Matches + public odds; a past date returns FT/HT results |
| `marksix [--last N] [--type All\|Normal\|SnowBall]` | Latest draws + prizes, plus a derived next-draw date |

Venues: `ST` Sha Tin, `HV` Happy Valley. All times HKT (+08:00), money HKD.

### Sample output (real values, 2027-01-01 evening HKT — they will age)

```console
$ ./bin/hkjc meetings --date 2027-01-01 --venue ST
{"type":"meeting","date":"2027-01-01","venue":"ST","venue_name":"Sha Tin","status":"CLOSED","races":11,"total_investment_hkd":1511098413, ...}

$ ./bin/hkjc results --date 2027-01-01 --venue ST --race 1
{"type":"race_result","date":"2027-01-01","venue":"ST","race":1,"name_en":"BIRCH HANDICAP","placings":[{"pos":1,"no":10,"horse_en":"ALWAYS FLUKE", ...}], ...}

$ ./bin/hkjc marksix --last 1
{"type":"marksix_draw","draw":"26/137","draw_date":"2026-12-27","numbers":[1,3,17,25,26,33],"extra":11, ...}
{"type":"marksix_next_derived","draw_date":"2027-01-02","weekday":"Sat","derived":true, ...}
```

Notes that matter: live **odds values are truncated upstream** (e.g. 7.5),
while **dividends are exact** (HK$75.50 per HK$10) — quote dividends for
settled races. The Mark Six next-draw date is derived from the Tue/Thu/Sat
schedule (`derived:true`); the next draw's snowball/estimated prize is not
exposed by the public operation, so verify estimates on hkjc.com.

## Data surfaces

- `POST https://info.cld.hkjc.com/graphql/base/` — HKJC's public frontend
  GraphQL. Auth-free, but it only accepts whitelisted query documents,
  effectively verbatim; a hand-trimmed query returns `WHITELIST_ERROR`.
  If HKJC rotates its frontend bundle, the CLI fails loudly (exit 1)
  rather than returning wrong data.
- `https://racing.hkjc.com` fixture-calendar HTML for upcoming meetings.

Query-document provenance and licensing are in [SKILL.md](SKILL.md).

## Discovery summary

Static analysis of the official Classic 3-in-1 Android app
(`com.hkjc.bet` v3.13.2, a 359 MiB fat APK) found a hybrid React Native
(Hermes) + native Kotlin/Compose app: 63,396 defined classes (only ~1,010
app-owned), a 10,170-module Metro bundle, 83 arm64 native libraries (one
app-owned), live odds pushed over MQTT, and — the key correction — **the app
does not use the GraphQL endpoint this CLI uses**; that surface belongs to
the eWin website. Full sanitized write-up: [docs/BREAKDOWN.md](docs/BREAKDOWN.md);
tools and coverage: [docs/METHOD.md](docs/METHOD.md).

## Boundaries

This project is read-only public information plus a high-level app
breakdown. It deliberately contains no APK, no decompiled code, no
disassembly, no credentials, and no details that would help bypass the
app's security controls. Login, betting, eWallet/payment, account opening,
streaming, and personalisation features were documented as account-bound
and excluded.

## Tests

```bash
python3 -m unittest discover -s tests -v            # offline tests
HKJC_LIVE_TESTS=1 python3 -m unittest discover -s tests -v   # + one live status call
```

## For AI agents / continuing development

Start with [AGENTS.md](AGENTS.md) — boundaries, repo map, output contract,
how to add a command, and the upstream-breakage playbook — then
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the command-to-operation
map and [docs/ROADMAP.md](docs/ROADMAP.md) for known limits and next work.
[llms.txt](llms.txt) indexes everything; `fixtures/` holds trimmed sample
outputs for offline development. To *use* the CLI as an agent, read
[SKILL.md](SKILL.md).

## License

MIT — see [LICENSE](LICENSE). HKJC, Classic 3-in-1, Racing Touch, Mark Six
and related names are trademarks of the Hong Kong Jockey Club; used here
descriptively only.
