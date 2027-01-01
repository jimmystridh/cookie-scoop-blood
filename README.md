# cookie_scoop (Blood)

[![CI](https://github.com/jimmystridh/cookie-scoop-blood/actions/workflows/ci.yml/badge.svg)](https://github.com/jimmystridh/cookie-scoop-blood/actions/workflows/ci.yml)

A port of [cookie-scoop](https://github.com/jimmystridh/cookie-scoop) to [Blood](https://github.com/anomalyco/blood) 0.0.30: a library and a CLI that read your own browser cookies for local tooling.

It reads Chrome, Edge, Firefox and Safari, and 24 more Chromium browsers and channels such as Brave, Arc and Vivaldi. It follows [sweet-cookie](https://github.com/steipete/sweet-cookie) 0.6.0 and [SweetCookieKit](https://github.com/steipete/SweetCookieKit) 0.6.3, the projects behind the Rust crate. [UPSTREAM.md](UPSTREAM.md) says what was ported.

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood pkg fetch
blood test
blood build cookie_scoop.main -o cookie-scoop
./cookie-scoop --url github.com --browsers firefox            # JSON
./cookie-scoop --url github.com --header                      # a Cookie header value
./cookie-scoop --domain example.com --all-profiles            # a domain and everything below it
./cookie-scoop --url github.com --chromium-browser brave
```

macOS may ask for permission the first time a Chromium browser is read, because its password is in the Keychain. Safari needs Full Disk Access. The output holds live sessions, so treat it like a password.

## As a library

Use Blood 0.0.30 and Clang 18 or newer (Apple Clang 17 on a Mac). Add the package to your app's `package.blood`:

```blood
Package {
    name: "example"
    entry: "example.main"
    toolchain: "0.0.30"
    deps: [
        Dep { name: "cookie_scoop", source: .Git { url: "https://github.com/jimmystridh/cookie-scoop-blood.git", branch: "main" }, caps: [.Clock, .Env, .Fs, .Process, .Random, .Stdio] }
    ]
    grants: [
        Grant { source: .Blood, via: ["cookie_scoop", "bsqlite"], caps: [.Clock, .Fs, .Random, .Stdio] }
    ]
}
```

Then run `blood pkg lock`. It records the chosen commit in `package.lock`: commit that file with your app, and use
`blood pkg update cookie_scoop` to pick up changes. In a workspace, `grants` belong in `workspace.blood`.

```blood
namespace example

pub fn main() -> u8 needs { cookie_scoop.Machine, std.sys.Stdio } {
    let options = cookie_scoop.Options { browsers: [.Firefox], names: ["session"] }
    let found = match (try cookie_scoop.get_cookies(["https://example.com"], options)) {
        .Ok(found) => found,
        .Err(e) => {
            std.sys.Stdio.eprintln(e.message())
            return 1
        }
    }
    for warning in found.warnings { std.sys.Stdio.eprintln("warning: $warning") }
    let header = cookie_scoop.to_cookie_header(found.cookies, cookie_scoop.HeaderOptions {})
    std.sys.Stdio.eprintln("${found.cookies.len()} cookies, a header of ${header.len()} bytes")
    0
}
```

- `get_cookies` returns what a browser would send to the given URLs. `get_cookies_for_domain` returns what is stored for a domain and the domains below it.
- What could not be read is a warning beside the cookies. Warnings never hold a cookie value. `Error` is for calls that read nothing: an unsupported system, an invalid domain, or a refused password.
- Provide your own `SafeStorage` layer to look up the browser password yourself, for example to remember it between calls.
- Databases are copied to a private temporary folder before they are read. The browser can stay open.

## Tests

`blood test` uses generated databases, made-up home folders and a stubbed process service. It never reads a real profile, keychain or keyring. `fixtures/` holds databases made by SQLite and OpenSSL; `uv run --no-project fixtures/make_fixtures.py` makes them again.

## Differences from cookie-scoop

- The Keychain is asked only when a matching cookie is encrypted, not on every read.
- macOS `v11` cookies, Firefox session cookies and the cookies of Safari profiles are read. So are the added browsers and Firefox's beta, developer and nightly builds.
- One odd row no longer hides the rest of a database. Damaged rows, session files and Safari files are reported.
- A Linux keyring that returns an empty password gives a warning.
- Windows is not supported. Reading a browser there is `Error.UnsupportedPlatform`; inline cookies still work.
- URL and origins are one list. The `debug` option, which did nothing, is gone.
- JSON uses `storeId`, as sweet-cookie does, not `store_id`.
- The CLI adds `--domain`, `--profile`, `--safari-profile`, `--firefox-build` and `--version`. `--sort` takes `name` or `none`, `--all-profiles` includes Safari, and warnings are printed with `--header`.
- The CLI refuses blank and unknown values. The crate ignores an unknown browser or mode.

## License

MIT
