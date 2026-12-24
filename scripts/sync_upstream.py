"""Compare the three upstreams with the snapshot in `upstream/`, and exit 1 on drift."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from fnmatch import fnmatch
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOTS = ROOT / "upstream"
TEST_MAP = SNAPSHOTS / "tests.json"

Files = dict[str, str]


@dataclass(frozen=True)
class Upstream:
    repository: str
    source: tuple[str, ...]
    tests: tuple[str, ...]
    version: tuple[str, str]
    public_api: Callable[[Files], dict[str, Any]]
    test_names: Callable[[str], list[str]]


ANONYMOUS = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}


def git(*args: str, cwd: Path) -> bytes:
    """Runs git without the user's configuration, so that it asks no keychain or SSH agent."""
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, stdout=subprocess.PIPE, env=os.environ | ANONYMOUS
    ).stdout


def fetched(repository: str, ref: str, into: Path) -> tuple[Path, str]:
    into.mkdir()
    git("init", "--quiet", "--bare", cwd=into)
    git("fetch", "--quiet", "--depth=1", repository, ref, cwd=into)
    return into, "FETCH_HEAD"


def files_at(repository: Path, revision: str) -> Files:
    archive = git("archive", "--format=tar", revision, cwd=repository)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        return {
            member.name: tar.extractfile(member).read().decode("utf-8", "replace")
            for member in tar
            if member.isfile()
        }


def matching(files: Files, patterns: tuple[str, ...]) -> Files:
    return {
        path: files[path]
        for path in sorted(files)
        if any(fnmatch(path, pattern) for pattern in patterns)
    }


def one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def declaration(text: str, start: int, body: bool) -> str:
    """The declaration at `start`: its signature, and its braces too when `body` is set."""
    depth = 0
    for at in range(start, len(text)):
        char = text[at]
        if char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif char == ";" and depth == 0:
            return one_line(text[start:at])
        elif char == "{" and depth == 0:
            if not body:
                return one_line(text[start:at])
            return one_line(text[start : closing(text, at) + 1])
        elif char == "\n" and depth == 0 and not body and not text[start:at].rstrip().endswith((",", "->")):
            following = text[at:].lstrip()
            if not following.startswith(("where", "->", "{", ".")):
                return one_line(text[start:at])
    return one_line(text[start:])


def closing(text: str, opening: int) -> int:
    pairs = {"(": ")", "{": "}", "[": "]"}
    want = [pairs[text[opening]]]
    at = opening + 1
    while want and at < len(text):
        char = text[at]
        if text.startswith("//", at):
            at = text.index("\n", at)
        elif text.startswith("/*", at):
            at = text.index("*/", at) + 1
        elif char in "\"'`":
            at = end_of_string(text, at)
        elif char in pairs:
            want.append(pairs[char])
        elif char == want[-1]:
            want.pop()
        at += 1
    return at - 1


def end_of_string(text: str, quote: int) -> int:
    at = quote + 1
    while text[at] != text[quote]:
        at += 2 if text[at] == "\\" else 1
    return at


def rust_api(files: Files) -> dict[str, Any]:
    api: dict[str, Any] = {}
    for path, text in files.items():
        if path.endswith("src/main.rs"):
            api["cli"] = declaration(text, text.index("struct "), body=True)
            continue
        found = [
            declaration(text, match.start(1), body=match[2] != "fn")
            for match in re.finditer(r"(?m)^[ \t]*(pub (?:async )?(fn|struct|enum|use|mod|const|type)\b)", text)
        ]
        if found:
            api[path] = found
    return api


def rust_tests(text: str) -> list[str]:
    return re.findall(r"#\[(?:tokio::)?test[^\]]*\]\s*(?:#\[[^\]]*\]\s*)*(?:async\s+)?fn\s+(\w+)", text)


def typescript_api(files: Files) -> dict[str, Any]:
    entry = "packages/core/src/index.ts"
    types = "packages/core/src/types.ts"
    public = "packages/core/src/public.ts"
    cli = "packages/core/src/cli.ts"
    return {
        entry: [declaration(files[entry], match.start(), body=True) for match in re.finditer(r"(?m)^export\b", files[entry])],
        types: [declaration(files[types], match.start(), body=True) for match in re.finditer(r"(?m)^export\b", files[types])],
        public: [
            declaration(files[public], match.start(), body=False)
            for match in re.finditer(r"(?m)^export (?:async )?function", files[public])
        ],
        "cli flags": sorted(set(re.findall(r'"(--?[a-z][a-z-]*)"', files[cli]))),
    }


def typescript_tests(text: str) -> list[str]:
    names = []
    for match in re.finditer(r"(?m)^\s*(?:it|test|itIf\w+)(\.each)?\s*\(", text):
        at = match.end() - 1
        if match[1]:
            at = text.index("(", closing(text, at) + 1)
        quote = re.compile(r"\s*").match(text, at + 1).end()
        if text[quote] not in "\"'`":
            raise SystemExit(f"test without a literal name: {text[at:at + 80]!r}")
        names.append(re.sub(r"\\(.)", r"\1", text[quote + 1 : end_of_string(text, quote)]))
    return names


def swift_api(files: Files) -> dict[str, Any]:
    api: dict[str, Any] = {}
    for path, text in files.items():
        found = [
            declaration(text, match.start(), body=False)
            for match in re.finditer(r"(?m)^[ \t]*public\b(?!\s+extension)", text)
        ]
        if found:
            api[path] = found
    catalog = files["Sources/SweetCookieKit/BrowserCookieModels.swift"]
    api["browsers"] = re.findall(r"(?m)^    case (\w+)$", catalog[catalog.index("public enum Browser:") :].split("\n}\n")[0])
    return api


def swift_tests(text: str) -> list[str]:
    return [match[1] or match[2] for match in re.finditer(r"@Test\b[^{}]*?\bfunc\s+(?:`([^`]+)`|(\w+))", text)]


UPSTREAMS = {
    "cookie-scoop": Upstream(
        repository="https://github.com/jimmystridh/cookie-scoop.git",
        source=("crates/cookie-scoop/src/*.rs", "crates/cookie-scoop-cli/src/*.rs"),
        tests=("crates/cookie-scoop/src/*.rs", "crates/cookie-scoop/tests/*.rs", "crates/cookie-scoop-cli/*.rs"),
        version=("crates/cookie-scoop/Cargo.toml", r'(?m)^version = "([^"]+)"'),
        public_api=rust_api,
        test_names=rust_tests,
    ),
    "sweet-cookie": Upstream(
        repository="https://github.com/steipete/sweet-cookie.git",
        source=("packages/core/src/*.ts",),
        tests=("packages/core/tests/*.test.ts", "packages/core/tests-bun/*.test.ts", "apps/extension/tests/*.test.ts"),
        version=("packages/core/package.json", r'"version": "([^"]+)"'),
        public_api=typescript_api,
        test_names=typescript_tests,
    ),
    "SweetCookieKit": Upstream(
        repository="https://github.com/steipete/SweetCookieKit.git",
        source=("Sources/SweetCookieKit/*.swift", "Examples/CookieCLI/Sources/*.swift"),
        tests=("Tests/SweetCookieKitTests/*.swift", "Examples/CookieCLI/Tests/*.swift"),
        version=("CHANGELOG.md", r"(?m)^## \[?v?(\d+\.\d+\.\d+)"),
        public_api=swift_api,
        test_names=swift_tests,
    ),
}


def contract(upstream: Upstream, files: Files, revision: str) -> dict[str, Any]:
    source = matching(files, upstream.source)
    version_file, version = upstream.version
    found = re.search(version, files.get(version_file, ""))
    tests = {path: upstream.test_names(text) for path, text in matching(files, upstream.tests).items()}
    return {
        "schema_version": 1,
        "repository": upstream.repository,
        "revision": revision,
        "version": found[1] if found else None,
        "public_api": upstream.public_api(source),
        "source_sha256": {path: hashlib.sha256(text.encode()).hexdigest() for path, text in source.items()},
        "tests": {path: names for path, names in tests.items() if names},
    }


def encoded(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def blood_tests() -> set[str]:
    return {
        json.loads(f'"{name}"')
        for path in ROOT.rglob("*_tests.blood")
        if ".blood" not in path.relative_to(ROOT).parts
        for name in re.findall(r'(?m)^test "((?:[^"\\]|\\.)*)"', path.read_text(encoding="utf-8"))
    }


def map_problems(name: str, tests: dict[str, list[str]], mapped: dict[str, Any], local: set[str]) -> list[str]:
    """What is wrong with the test map of one upstream."""
    reasons, entries = mapped["reasons"], mapped["upstreams"].get(name, {})
    problems = []
    for path, names in tests.items():
        for test, count in Counter(names).items():
            if count > 1:
                problems.append(f"{path}: two tests named {test!r}")
            if test not in entries.get(path, {}):
                problems.append(f"{path}: {test!r} has no entry")
    for path, listed in entries.items():
        for test, target in listed.items():
            if test not in tests.get(path, []):
                problems.append(f"{path}: {test!r} is not an upstream test")
            for blood in target.get("blood", []):
                if blood not in local:
                    problems.append(f"{path}: {test!r} names a Blood test that does not exist: {blood!r}")
            if "reason" in target and target["reason"] not in reasons:
                problems.append(f"{path}: {test!r} has an unknown reason {target['reason']!r}")
            if not target.get("blood") and "reason" not in target:
                problems.append(f"{path}: {test!r} has neither a Blood test nor a reason")
    return problems


def coverage(name: str, mapped: dict[str, Any]) -> str:
    targets = [target for listed in mapped["upstreams"].get(name, {}).values() for target in listed.values()]
    ported = sum(1 for target in targets if target.get("blood") and "reason" not in target)
    partly = sum(1 for target in targets if target.get("blood") and "reason" in target)
    return f"{len(targets)} tests: {ported} ported, {partly} in part, {len(targets) - ported - partly} not"


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="exit 1 when an upstream differs from its snapshot")
    mode.add_argument("--write", action="store_true", help="replace the snapshots")
    parser.add_argument("--only", choices=UPSTREAMS, action="append", help="just this upstream; repeatable")
    parser.add_argument("--ref", help="commit, tag or branch to read (default: the commit in the snapshot)")
    parser.add_argument(
        "--source",
        action="append",
        default=[],
        metavar="NAME=PATH",
        help="read this upstream from a local clone instead of GitHub; repeatable",
    )
    return parser.parse_args()


def main() -> int:
    args = arguments()
    clones = dict(source.split("=", 1) for source in args.source)
    if unknown := clones.keys() - UPSTREAMS.keys():
        raise SystemExit(f"unknown upstream in --source: {', '.join(sorted(unknown))}")
    mapped = json.loads(TEST_MAP.read_text(encoding="utf-8"))
    local = blood_tests()
    drifted = False

    with tempfile.TemporaryDirectory(prefix="cookie-scoop-upstream-") as temp:
        for name in args.only or UPSTREAMS:
            upstream, snapshot = UPSTREAMS[name], SNAPSHOTS / f"{name}.json"
            expected = snapshot.read_text(encoding="utf-8") if snapshot.exists() else ""
            ref = args.ref or (json.loads(expected)["revision"] if expected else "HEAD")
            if name in clones:
                repository, revision = Path(clones[name]).resolve(), ref
            else:
                repository, revision = fetched(upstream.repository, ref, Path(temp) / name)
            commit = git("rev-parse", f"{revision}^{{commit}}", cwd=repository).decode().strip()
            found = contract(upstream, files_at(repository, commit), commit)
            actual = encoded(found)

            if args.write:
                snapshot.write_text(actual, encoding="utf-8")
                print(f"{name}: wrote upstream/{snapshot.name} for {commit}")
            elif actual != expected:
                drifted = True
                sys.stdout.writelines(
                    difflib.unified_diff(
                        expected.splitlines(keepends=True),
                        actual.splitlines(keepends=True),
                        fromfile=f"upstream/{snapshot.name}",
                        tofile=f"{name}@{commit}",
                    )
                )
            else:
                print(f"{name}: matches {commit}")

            problems = map_problems(name, found["tests"], mapped, local)
            for problem in problems:
                print(f"{name}: {problem}")
            drifted |= bool(problems)
            print(f"{name}: {coverage(name, mapped)}")
    return 1 if drifted else 0


if __name__ == "__main__":
    raise SystemExit(main())
