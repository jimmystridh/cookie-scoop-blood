# Upstream

This package was ported on 2026-12-24 from three sources. The Rust crate is the base. It is itself a port of the other two and lags behind them, so their later changes were ported from the originals.

| Source | Version | Commit | Last sync of the Rust crate |
|---|---|---|---|
| [cookie-scoop](https://github.com/jimmystridh/cookie-scoop) (Rust) | 0.2.0 | `deecf2683a1ab1c7e144597b115ebe222b302efb` | |
| [sweet-cookie](https://github.com/steipete/sweet-cookie) (TypeScript) | 0.6.0 | `fdde9a7d77f2ddf93f1693609f006698b8a40dd8` | `68fad3c`, 12 commits earlier |
| [SweetCookieKit](https://github.com/steipete/SweetCookieKit) (Swift) | 0.6.3 | `52799e7dca6bba01b9092affeb7ef808c323120c` | `4d5b71f`, 63 commits earlier |

## Covered

- Cookies for URLs, and for a domain with everything below it.
- Chromium on macOS and Linux: 26 browsers and channels, profiles by name, display name or path, `v10` and `v11` values, the host binding of schema 24, Keychain, `secret-tool` and KWallet.
- Firefox on macOS and Linux: five builds, native, Snap and Flatpak profiles, and the session cookies in Firefox's recovery files.
- Safari on macOS: the main store and the stores of its profiles.
- Inline cookies as JSON, base64 or a file.
- The CLI.

A locked or running browser is no obstacle. The database and its `-wal` file are copied to a private temporary folder, read there and removed, also after a failure. The `-shm` file is not copied: it is an index that a reader rebuilds, and a copy taken at another moment than the log could be wrong. If there is a `-wal` file that cannot be copied, the read fails with a warning, because the result would be out of date.

## Not ported

- **Windows.** There is no DPAPI binding in Blood, and the crate runs PowerShell for it. Profile paths, the DPAPI master key and AES-GCM values are left out. Reading a browser store there is `Error.UnsupportedPlatform`.
- **Chromium `v20` values** (App-Bound Encryption). No source decrypts them. They are counted in a warning.
- **Local Storage** from SweetCookieKit, with its LevelDB and Snappy readers. The crate has no such feature.
- **Keychain interaction** from SweetCookieKit: its choice whether macOS may show a prompt. The `security` command has no such switch.
- **Contains and exact domain matching** from SweetCookieKit, and its query for every cookie of every site.
- **The browser extension**, the Bun and Node loaders and the Linux proof script of sweet-cookie.
- **The crate's public `providers` and `util` modules.** They are private here.
- **`debug`** from the crate's options, which nothing reads.

## Tests

`upstream/tests.json` maps every upstream test. The counts are printed by `scripts/sync_upstream.py --check`.

| Source | Tests | Ported | In part | Not |
|---|---|---|---|---|
| cookie-scoop | 39 | 36 | 2 | 1 |
| sweet-cookie | 222 | 177 | 13 | 32 |
| SweetCookieKit | 150 | 57 | 9 | 84 |

A parameterized upstream test counts once. Of the 84 Swift tests without a counterpart, 66 are about Local Storage.

No test or check has read a real browser profile, keychain or keyring. Decryption is checked with values sealed by OpenSSL, and with the vectors of RFC 6070, NIST SP 800-38A and FIPS 197. It has not been tried against a real browser.

## sweet-cookie, `68fad3c..fdde9a7`

| Commit | Change | Here |
|---|---|---|
| `ef15454` | development tooling | not applicable |
| `ac48dc6` | time limit for a Windows test fixture | not applicable |
| `489f30e` | release 0.4.6 | not applicable |
| `9ac8a8d` | the caller can resolve Safe Storage passwords | ported as the `SafeStorage` service |
| `1eb490e` | export of a stored domain | ported as `get_cookies_for_domain` and `--domain` |
| `5b6fa69` | release 0.5.0 | not applicable |
| `d3777bb` | macOS `v11` values use another salt | ported |
| `4be2b3b` | development tooling | not applicable |
| `f0f44cd` | extension previews, Node's SQLite warning handler | not applicable: neither exists here |
| `9b5e02d` | release 0.5.1 | not applicable |
| `9ab0ddf` | the CLI refuses blank filters and has `--version` | ported |
| `fdde9a7` | release 0.6.0 | not applicable |

## SweetCookieKit, `4d5b71f..v0.6.3`

| Commit | Change | Here |
|---|---|---|
| `209d26b` | Comet | ported |
| `168c704` | cookie stores of Safari profiles | ported |
| `7096264` | Yandex, and a Safe Storage key for each browser | ported |
| `bb9c182` | stricter parsers | ported for Safari; LevelDB and Snappy not applicable |
| `dd5e743` | Firefox channels | ported |
| `ae5cba4`, `e9aa776` | `v10` values with an inline IV, and a test | superseded by `c105de3`: the 32 bytes were the domain hash |
| `c105de3` | the domain hash of schema 24 is checked | ported |
| `2f4cd48`, `881be74` | the stored scope of a cookie is kept | ported |
| `734ca84` | Aside, Opera, Opera Neon | ported |
| `f22dc70` | Ego Lite | ported |
| `06fcc07` | hosts are checked before the key is requested | ported |
| `3314b69` | Claude desktop, only when asked for | ported |
| `d1e56c6`, `3960c33` | idle databases in WAL mode | ported |
| `cefa23b` | session cookies in Firefox's recovery files | ported |
| `c81bb32` | SQL filters match a domain literally | ported: rows are matched in code, not in SQL |
| `c1184ef` | Brave Origin | ported |
| `6ba4d63` | Chrome Dev | ported |
| `10d08f0` | scope, isolation and SameSite are kept | ported, but an unset SameSite is not reported as `Lax` |
| `05b278d` | a failed copy is removed | ported; Snappy lengths not applicable |
| `4b3f557` | empty domains and browser lists are refused | ported |
| `0557b63`, `6c5bd5a`, `c5df57b` | Keychain prompts | not applicable: `security` has no such switch |
| `08d7750`, `29e7af6`, `f3ee1c9`, `2cceb19`, `b89dd93` | Local Storage | not ported |
| `2c74cf9`, `2fb212f`, `37e795b`, `a480ec9`, `7bc8e92`, `56c2d50` | copyright, dependencies, documents, CI | not applicable |
| `21bedea`, `fa51d0b`, `fdac242`, `228c792`, `1c03e18`, `d5ea6d9`, `aa9fbef`, `cb1f3bd`, `b118aa1`, `eb72970`, `7c1dbb6`, `80b4de8`, `7970dc9`, `95ee980`, `9ae7dca`, `24f3125`, `dbd72ef`, `5b0aead`, `1cd11bb`, `4f69aa7`, `f9cb835`, `11f3623`, `5b09b84`, `f06b9da`, `2aeca84`, `52799e7` | releases | not applicable |

ChatGPT Atlas, Helium, Vivaldi, Zen and the beta and canary builds of Chrome, Arc, Brave and Edge are older than `4d5b71f`. The crate never had them. They were ported too.

## Where the sources disagree

The Rust crate decides, unless it is wrong.

- `secret-tool` is asked by application first, then by service and account. sweet-cookie does the reverse.
- A profile that is named is read from the first root that has it. Only all profiles reads every root.
- A SameSite that the browser stored as unset or unknown is left out. SweetCookieKit reports `Lax` for unset, and drops a Firefox cookie with an unknown one.
- Cookies without a name are left out. SweetCookieKit returns them from Firefox's recovery files.
- Warnings use the crate's wording.
- Repeating an option that takes one value is an error. sweet-cookie takes the last.
- `--header` prints the value without `Cookie: `, and keeps repeated names unless `--dedupe-by-name` is given.
- `store_id` is set only when several profiles are asked for.
- A Safari record may be 48 bytes long. SweetCookieKit wants 56.

Where the crate was not followed:

- A truncated Safari file is refused as a whole, as in SweetCookieKit, and gives a warning. The crate and sweet-cookie return what they have and say nothing.
- A damaged Firefox session file gives a warning. SweetCookieKit says nothing.
- An inline file that cannot be read gives a warning. The sources say nothing and go on to the browsers.
- CBC padding is checked strictly.

A browser channel without a Safe Storage name of its own uses its vendor's. SweetCookieKit tries every name it knows, which can show several prompts.

## Problems found in cookie-scoop 0.2.0

Line numbers are for `deecf26`, below `crates/cookie-scoop/src/` unless another crate is named.

On 2026-12-24 all of them except the unused `debug` were fixed in a checkout of the crate, together with `06fcc07`, `d3777bb`, the Safari part of `bb9c182`, the blank CLI values of `9ab0ddf` and the empty CLI selections of `4b3f557`. Those fixes are not committed or released, so this port stays pinned to `deecf26`.

- `providers/chromium/mod.rs:130`: the Keychain is asked before the database is opened, also when no cookie matches or needs it.
- `providers/chromium/crypto.rs:29`: macOS `v11` values are opened with the `v10` salt, so they fail.
- `providers/chromium/shared.rs:129-204` and `providers/firefox.rs:122-167`: a row with a value of another type ends the whole read, and every cookie of that database is lost.
- `util/sqlite.rs:23`: a `-wal` file that cannot be copied is ignored, and the newest cookies are missing without a warning.
- `providers/chromium/linux_keyring.rs:80,118`: an empty `secret-tool` answer and a KWallet failure text give an empty password without a warning.
- `providers/safari.rs:119`: a store that macOS refuses to show counts as not found, so nothing hints at Full Disk Access.
- `providers/safari.rs:127-161`: a file of another kind gives nothing, and a truncated one gives a part, without a warning.
- `providers/inline.rs:87`: a cookie with a fractional `expires` or another case of `sameSite` is dropped without a warning.
- `types.rs:73`: `store_id` is written to JSON as `store_id`. sweet-cookie writes `storeId`.
- `types.rs:118`: nothing reads `debug`.
- `crates/cookie-scoop-cli/src/main.rs:107`: `--sort` is on and cannot be turned off.
- `crates/cookie-scoop-cli/src/main.rs:121`: an unknown browser is ignored. If all are unknown, the default browsers are read.
- `crates/cookie-scoop-cli/src/main.rs:125-128`: an unknown mode becomes `merge`, and the default hides `SWEET_COOKIE_MODE`.
- `crates/cookie-scoop-cli/src/main.rs:179`: without `--debug`, `--header` hides every warning.

These upstream changes are missing there as well: `9ac8a8d`, `1eb490e`, `d3777bb` and `9ab0ddf` from sweet-cookie; `06fcc07`, `168c704`, `cefa23b`, `4b3f557`, the Safari part of `bb9c182` and every added browser and Firefox channel from SweetCookieKit. The crate already keeps scope and isolation, checks the domain hash and removes failed copies. It probably reads idle WAL databases: SQLite 3.49, opened read-only as the crate does it, reads the fixture.

## Found in Blood 0.0.19

The port was written with 0.0.19 and now uses 0.0.22. Unless it says so, a point was not checked again.

- `std.crypto` has no PBKDF2 and no AES-CBC, also in 0.0.22. Both are in `crypto.blood`. AES there uses table lookups and is not constant-time. That is fine for local files, but use `std` once it has them.
- `bsqlite` refuses `query("PRAGMA user_version")` and `pragma_table_info`. The version is read with `prepare` and `step`, and missing columns are found in the result of `SELECT *`.
- `cli` takes the next word as an option's value even when it is a flag, so `--profile --debug` would name a profile `--debug`. `main.blood` refuses that before parsing.
- `blood test FILE` is slow when many tests reach a function that does not compile. With `fails { lz4.Error }` taken off `packed_json` in `stub_tests.blood`, `firefox/recovery_tests.blood` took 2:45 minutes and 314 CPU seconds to say so, all of it at the end. It takes 53 seconds when it compiles. `blood check FILE --all-errors` names the fault in 7 seconds, so run that first.

## Next sync

1. Run `uv run --no-project scripts/sync_upstream.py --check --ref HEAD`. It exits with 1 and prints what changed.
2. For each source, list the commits since the one above: `git log --no-merges --reverse OLD..NEW`.
3. Port what changes the library or the CLI, with its tests. Fixes come before new browsers.
4. Add every commit to the table of its source, as ported or not applicable.
5. Run the script with `--write --only NAME --ref COMMIT`, and complete `upstream/tests.json` until `--check` is clean.
6. Update the commits and counts in this file and the versions in `README.md`.
7. Run `blood check`, `blood lint` and `blood test`.
