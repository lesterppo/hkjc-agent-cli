# HKJC Classic 3-in-1 — app & data-surface breakdown (sanitized summary)

Static, read-only breakdown done 2027-01-01 (HKT) to build the keyless
`bin/hkjc` CLI in this repo. No login, no betting, no APK/code execution,
no bypassing of security controls, no secrets extracted or reported.
This is a summary: raw decompilation/disassembly output, fixtures, and
recon notes are **not** published. Security-sensitive implementation
specifics are deliberately generalised.

## 1. App identity

| Field | Value |
|---|---|
| App | HKJC Classic 3-in-1 — Racing, Football and Mark Six mobile betting app |
| Official page | `https://m.hkjc.com/en/betting-apps-and-website.html` |
| Android distribution | Not on Google Play (betting app); direct sideload APK from HKJC's own download page (`appsdownload.hkjc.com`) |
| Package / version | `com.hkjc.bet` · 3.13.2 (build 22009) |
| Size | 376,245,235 B (359 MiB) — a fat/universal APK with no splits |
| SDK | minSdk 26, target/compileSdk 36 |
| Signing | APK Signature Scheme v1+v2+v3, self-signed HKJC certificate |

Sibling products on the same page: **Racing Touch** (racing-only app),
**HKJC TV** (streaming), **eWin** (the betting website), plus a Members'
app elsewhere. Classic 3-in-1 is the combined Racing+Football+Mark Six app.

## 2. Tech stack

**Hybrid: React Native (Hermes) + native Kotlin/Jetpack Compose + many
vendor SDKs.** Not Flutter/Cordova/Capacitor/Unity/Xamarin.

- 3,697 APK entries: 303 native libraries (375 MB across 4+ ABIs),
  7 dex files (58.8 MB), 2,974 resource files, 104 MB of assets.
- React Native with a 24.5 MB Hermes bytecode bundle; React 19.
- Native: Kotlin + coroutines, Compose, Room, WorkManager, DataStore,
  CameraX.
- Networking: OkHttp/Retrofit; live odds are pushed to the app over MQTT.
- Identity/eKYC vendor SDKs consistent with HKID OCR + face liveness +
  biometric/FIDO login for account opening.
- Streaming vendor stack with DRM; analytics/engagement SDKs; indoor
  maps/beacon SDKs.
- Hardening present: certificate pinning, root detection, and Play
  Integrity — noted as present only; locations and mechanics are not
  documented here.

## 3. Permissions & components

- **40 uses-permissions.** Notable: internet; fine/coarse/background
  location; camera (a required feature) and record audio; phone state;
  calendar read/write; Bluetooth; notifications; biometric/fingerprint;
  install-packages (the self-update flow expected of a sideloaded app);
  screen-capture detection; picture-in-picture.
- Components: 42 activities, 28 services, 21 receivers, 9 providers.
  Exported surface is small: 3 activities, 2 services, 6 receivers,
  0 providers.
- Deep-link schemes exist for the app (`hkjc3in1://`, `hkjcbet://`);
  paths are not enumerated here.
- No debuggable flag, no cleartext-traffic opt-in.

## 4. Architecture findings

Coverage achieved by static analysis (see [METHOD.md](METHOD.md)):

| Layer | Coverage |
|---|---|
| DEX/Java | 63,396/63,396 defined classes categorised; 33,078 decompiled files; 355 methods with decompiler errors emitted inline |
| Hermes JS | 89,129/89,129 functions disassembled (4.07M instructions); 94,121 strings; whole-bundle pseudo-JS generated locally |
| Native | 83/83 arm64 libraries attributed to vendors; the single app-owned library fully decompiled (731/731 exports) |
| Resources/assets | 3,697 entries inventoried by name/type/count; contents not extracted |

Headlines:

- **Most code is not HKJC's.** Of 63,396 classes, only ~1,010 are
  app-owned (`com.hkjc.*`); the rest is Google/AndroidX, Compose, media,
  crypto, analytics, and other vendor SDKs. R8 obfuscation is partial:
  package/class names survive, method names are shortened.
- **Native side is mostly thin bridges.** Per-feature React Native bridge
  modules (football, Mark Six, betslip, discover, login, account,
  analytics) plus one larger native racing module, livestreaming,
  biometrics, auth, and maps. Most feature logic lives in the JS bundle.
- **The JS bundle is a Metro bundle of 10,170 modules** (an early count of
  607 was the Hermes CJS table, not the app module count). App packages
  cover racing, football, Mark Six, betslip, discover, account, login,
  account-opening, navigation, streaming, and messaging.
- **The giant function is animation data.** One anonymous function was
  4.46 MB — 24% of all bytecode. Disassembly showed it is a Lottie
  animation JSON inlined as object construction, used by the
  account-opening status screens. Several other large "functions" are
  likewise animation/data modules.
- **State/navigation**: legacy Redux with redux-observable epics and
  Immutable, split into multiple per-package stores; react-navigation
  with custom routers and deep-link handling. Feature control is
  server-driven via a CMS config tree.
- **Legacy transaction library**: exactly one native library is
  app-owned — a legacy C transaction core ported wholesale, with thin
  JNI wrappers; most of its surface appears unused by current Java code.
  It was documented at architecture level and never invoked. Protocol
  and cryptography details are not published here.
- **Storage/crypto architecture**: AsyncStorage, Room, DataStore, and
  platform keystore-backed encrypted storage are used. Architecture
  only — no keys or values were examined.

## 5. Public vs account-bound surfaces

| Area | Public (no login) → CLI | Account-bound → excluded |
|---|---|---|
| Racing | meetings, race card, pool odds, results/dividends, fixture calendar | Quick Bet, betslip/All Up, Racing Notes, Discover, offers |
| Football | match list, public odds, results | betting, in-play wagering |
| Mark Six | latest draws, prizes, derived next-draw date | ticket purchase; next-draw snowball/estimate (not in public op) |
| Account | — | login, account opening/eKYC, eWallet, FPS, bank/mobile updates |
| Media | — | live streaming/DRM, HKJC TV, PiP |

## 6. Data surfaces the CLI uses — and a key correction

- **`POST https://info.cld.hkjc.com/graphql/base/`** — HKJC's public
  frontend GraphQL. Auth-free but **whitelisted operations only,
  effectively verbatim-document matching**: a hand-trimmed query returns
  `WHITELIST_ERROR`. Working operations cover race meetings/cards, pool
  odds, results/dividends, football matches/results, and Mark Six draws.
- **`https://racing.hkjc.com`** fixture-calendar HTML — the public source
  for upcoming meetings.

**Correction:** the Classic 3-in-1 app itself does **not** use that
GraphQL endpoint — the host is absent from its bundle and sources, and it
contains no GraphQL client library. The endpoint belongs to the eWin
website. The app's own GraphQL use is limited to a handful of
CMS/notification content operations. No new public surface was found in
the app, so the CLI wraps the website's public surfaces, which carry the
same racing/football/Mark Six information.

## 7. Upstream quirks the CLI encodes

- Pool order is not guaranteed → key/sort by odds type. Live odds values
  are truncated upstream (7.5) while dividends are exact (HK$75.50 per
  HK$10) → quote dividends for settled races.
- Runner lists include standbys → a `status` field distinguishes them.
- Football match listing ignores pagination (~100 matches); too many
  odds types in one call errors downstream. Result rows need stage/type
  interpretation to separate half-time/full-time scores.
- Mark Six winning units arrive ×10 → the CLI divides. Next-draw date is
  derived from the Tue/Thu/Sat schedule and flagged `derived:true`.
- Responses may arrive gzip-compressed unasked; the CLI handles it.
  Requests are throttled (≥600 ms) and cached (30 s); 429/403 is a hard
  stop.

## 8. Verified live values (2027-01-01 evening HKT)

- Sha Tin meeting, 11 races, closed, turnover HK$1,511,098,413. Race 1
  winner #10 ALWAYS FLUKE (WIN dividend 75.50, QIN 145.50, QTT 35,958).
- Next fixture then: Wed 2027-01-06, Happy Valley night, 9 races.
- Football: 98 matches listed that evening.
- Mark Six latest draw 26/137 (2026-12-27): 1 3 17 25 26 33 + 11;
  next draw derived Sat 2027-01-02.

## 9. Limits

- Static analysis only: runtime behaviour was not observed, by design.
- Remaining gaps by scope: 355 decompiler-error methods, vendor native
  library bodies, non-arm64 ABIs, and asset/resource contents.
- The CLI depends on whitelisted query documents staying current; HKJC
  bundle rotation breaks it loudly (exit 1, `WHITELIST_ERROR`), never
  silently.
- The APK's download-page terms prohibit modification/redistribution;
  the analysed copy was kept local for static inspection only and is
  not redistributed here.
