# Roadmap — known limits and candidate next work

State as of 2027-01-01. Read [../AGENTS.md](../AGENTS.md) boundaries first:
everything here is read-only public information. Priorities are suggestions
for the next agent/human; verify upstream behaviour live before building.

## Known limits (by design or upstream)

- **Whitelist fragility**: embedded GraphQL documents go stale when HKJC
  rotates its public frontend bundle → `WHITELIST_ERROR`, exit 1. Playbook
  in AGENTS.md. This is the single most likely breakage.
- **Mark Six next draw**: date derived from Tue/Thu/Sat schedule;
  snowball/estimated prize not exposed by the public operation.
- **Odds truncation**: live odds values truncated upstream; only dividends
  are exact. Documented in output, not fixable client-side.
- **Future cards** publish ~2 days ahead; before that only fixture-level
  info (venue/session/race count) exists.
- **Football list** returns ~100 matches regardless of pagination;
  `--limit` trims client-side. No tournament/team filter flags yet, though
  the document accepts `tournIds`/`teamId` variables.
- **Historical depth**: past meetings/results work for recent dates;
  how far back the public operation serves is unverified.
- **Single-file CLI**: parsers are unit-testable via module loading
  (see `tests/`), but command functions print directly; no library API.

## Candidate work (rough priority / effort)

1. **Whitelist-rotation detector** (S): a scheduled/manual check that runs
   `status` + one call per document and reports which `Q_*` went stale.
   Must respect throttle courtesy; no aggressive polling.
2. **Football filters** (S): `--tournament` / `--team` using existing
   document variables; verify variable semantics live first.
3. **Fixture-based `card` preview** (S): for future dates, emit the fixture
   record with a clear `card_unpublished` note instead of exit 1 — decide
   contract first (empty-vs-error), update tests/docs together.
4. **Mark Six snowball source** (M): check whether any *public* HKJC page
   exposes next-draw estimate/snowball in machine-readable form; only add
   if unauthenticated and stable, flagged with source + fetch time.
5. **TV programme listings** (M): a public channel-listing surface was
   noted during analysis as a candidate only — re-verify it is public,
   unauthenticated, and worth the maintenance before adding a command.
6. **More offline coverage** (S): fixture-driven tests for `cmd_*` output
   shaping by monkeypatching `gql`/`_fetch`; golden-file comparisons
   against `fixtures/`.
7. **Packaging** (M): `pyproject.toml` + console entry point while keeping
   `bin/hkjc` working standalone; only if it doesn't add install friction
   for agents (zero-install is a feature).
8. **Historical results range probe** (S): document how far back
   `results`/`meetings` actually serve; encode the limit in SKILL.md.

## Explicitly out of scope (do not build)

- Login, betting/betslip/Quick Bet/All Up, eWallet/FPS/payment, account
  opening/management, Racing Notes, Discover personalisation, streaming.
- Odds polling/streaming loops, MQTT subscription to live odds push,
  automated betting or staking advice features.
- Bypassing any app/website security control, geo/age gates, or rate
  limits; scraping login-walled pages; redistributing HKJC code/assets.
- Publishing decompiled material or security-control specifics in docs.
