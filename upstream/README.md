# Upstream snapshots

One snapshot for each source, with its public API, a hash of every source file and the name of every test:

- `cookie-scoop.json`: the Rust crate
- `sweet-cookie.json`: the TypeScript package
- `SweetCookieKit.json`: the Swift package

`tests.json` maps every upstream test to its Blood tests. A `reason` says why there is none, or, beside `blood`, which part is not covered.

Check the pinned commits, and that the map is complete and names real tests:

```sh
uv run --no-project scripts/sync_upstream.py --check
```

Look for drift. The command prints the difference and exits with 1:

```sh
uv run --no-project scripts/sync_upstream.py --check --ref HEAD
```

`--only NAME` checks one source. `--source NAME=PATH` reads it from a local clone. After porting a change, use `--write --only NAME --ref COMMIT`, then complete `tests.json`. The steps are in [UPSTREAM.md](../UPSTREAM.md).
