# Method — how the breakdown was done

Static analysis only, on 2027-01-01 (HKT). The app was never executed,
no account was used, no security control was bypassed, and no secrets
were extracted. This page records tools, versions, and coverage so the
work is reproducible on your own legitimately obtained copy. It is a
generic recipe, not a bypass guide: analyse only software you are
entitled to inspect, respect its licence/terms, and do not redistribute
proprietary code or assets.

## Tools used

| Tool | Version | Role |
|---|---|---|
| hermes-rea-cli (`rea-ai`) | wrapper over rea-agents 7.2.0 | Agent-native front end for REA: APK overview, class lookup, JNI bindings, signature inspection |
| REA (`rea-agents`) | 7.2.0 | Reverse-engineering engine (jadx/apktool/Ghidra providers) |
| jadx | 1.5.7 | DEX → Java decompilation |
| apktool | 3.1.0 | Manifest/resource decoding |
| Ghidra | 12.2 | Native library decompilation |
| hermes-dec | 0.1.8 | Hermes bytecode (v96) disassembly + pseudo-JS decompilation |
| Temurin JDK | 17 / 21 / 25 | Runtimes for jadx/apktool, REA, and Ghidra respectively |
| Python 3 stdlib | 3.12 | Inventory parsers (zip census, binary-XML manifest, DEX/native/Hermes table parsing) |

All installs were home-scoped with vendor checksum verification.

## Coverage

| Layer | Examined | Method | Remainder |
|---|---|---|---|
| APK inventory | 3,697 entries | zip census + manifest parse | — |
| DEX/Java | 63,396/63,396 classes categorised; 33,078 files | jadx per-dex (whole-APK run hit a RAM tail; splitting by dex closed it) | 355 methods with decompiler errors, emitted inline |
| Hermes JS | 89,129/89,129 functions; 4,065,023 instructions; 94,121 strings | hermes-dec disassembler + decompiler; module attribution via the Metro `__d` registry and closure graph | — |
| Native (arm64) | 83/83 libraries attributed; 1 app-owned library decompiled 731/731 exports | ELF/JNI inventory + Ghidra | Vendor library bodies and other ABIs, by scope |
| Resources/assets | 3,697 entries by name/type/count | inventory only | Contents not extracted, by scope |
| Runtime | — | deliberately not executed | Static boundary |

## Generic reproduction outline

1. **Obtain the app from the official source only** and record its
   identity (package, version, size, hash) before touching it.
2. **Inventory first**: archive listing, manifest (permissions,
   components, exported surface), dex/native/asset census. This alone
   identifies the stack (here: React Native/Hermes + Kotlin/Compose).
3. **Decompile DEX with jadx**, splitting by dex file if a fat APK
   exhausts memory; account for every defined class as decompiled,
   inlined/synthetic, renamed, or error-marked — counts, not vibes.
4. **Disassemble the Hermes bundle** with a version-matched tool
   (check bytecode version support first); attribute functions to
   modules before drawing architecture conclusions, and expect large
   "functions" to be inlined data (here: animation JSON).
5. **Inventory native libraries** (exports, JNI surface, vendor
   attribution); decompile only app-owned libraries in depth.
6. **Map public vs account-bound surfaces** from the feature/module
   structure, then build only against public, unauthenticated surfaces.
   Verify each CLI command live, including error cases and exit codes.
7. **Sanitize before publishing**: summaries and counts only; no
   proprietary code/assets, no credentials, and generalise
   security-control implementation details.

## CLI verification

The CLI was live-tested against the public surfaces (every command,
bad-input exit codes, empty-result handling, JSONL validity) — 18/18
checks passed on 2027-01-01, with retests after each analysis pass.
Offline tests for this repo are in `tests/`; one live check is available
behind `HKJC_LIVE_TESTS=1`.
