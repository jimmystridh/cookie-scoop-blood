"""Writes the cookie databases in this folder with SQLite itself, so the tests do not only read
databases that the port's own SQLite package wrote. Every value is made up.

Run: uv run --no-project fixtures/make_fixtures.py
"""

import hashlib
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent
PASSWORD = b"fixture-password"

CHROMIUM_SCHEMA = """
CREATE TABLE meta(key LONGVARCHAR NOT NULL UNIQUE PRIMARY KEY, value LONGVARCHAR);
CREATE TABLE cookies(
  creation_utc INTEGER NOT NULL, host_key TEXT NOT NULL, top_frame_site_key TEXT NOT NULL,
  name TEXT NOT NULL, value TEXT NOT NULL, encrypted_value BLOB NOT NULL, path TEXT NOT NULL,
  expires_utc INTEGER NOT NULL, is_secure INTEGER NOT NULL, is_httponly INTEGER NOT NULL,
  last_access_utc INTEGER NOT NULL, has_expires INTEGER NOT NULL, is_persistent INTEGER NOT NULL,
  priority INTEGER NOT NULL, samesite INTEGER NOT NULL, source_scheme INTEGER NOT NULL,
  source_port INTEGER NOT NULL, last_update_utc INTEGER NOT NULL, source_type INTEGER NOT NULL,
  has_cross_site_ancestor INTEGER NOT NULL);
CREATE UNIQUE INDEX cookies_unique_index ON cookies(
  host_key, top_frame_site_key, has_cross_site_ancestor, name, path, source_scheme, source_port);
INSERT INTO meta VALUES('version', '24');
"""

FIREFOX_SCHEMA = """
CREATE TABLE moz_cookies(
  id INTEGER PRIMARY KEY, originAttributes TEXT NOT NULL DEFAULT '', name TEXT, value TEXT,
  host TEXT, path TEXT, expiry INTEGER, lastAccessed INTEGER, creationTime INTEGER,
  isSecure INTEGER, isHttpOnly INTEGER, inBrowserElement INTEGER DEFAULT 0,
  sameSite INTEGER DEFAULT 0, schemeMap INTEGER DEFAULT 0,
  isPartitionedAttributeSet INTEGER DEFAULT 0, updateTime INTEGER,
  CONSTRAINT moz_uniqueid UNIQUE(name, host, path, originAttributes));
PRAGMA user_version = 16;
"""


def seal(value: str, host: str) -> bytes:
    key = hashlib.pbkdf2_hmac("sha1", PASSWORD, b"saltysalt", 1003, 16)
    plain = hashlib.sha256(host.encode()).digest() + value.encode()
    command = ["openssl", "enc", "-aes-128-cbc", "-K", key.hex(), "-iv", (b" " * 16).hex()]
    return b"v10" + subprocess.run(command, input=plain, capture_output=True, check=True).stdout


def add_chromium(database: sqlite3.Connection, name: str, value: str, host: str) -> None:
    database.execute(
        "INSERT INTO cookies VALUES(1,?,'',?,'',?,'/',0,1,1,1,0,0,1,1,2,443,1,0,0)",
        (host, name, seal(value, host)),
    )
    database.commit()


def add_firefox(database: sqlite3.Connection, name: str, value: str) -> None:
    database.execute(
        "INSERT INTO moz_cookies(name,value,host,path,expiry,isSecure,isHttpOnly,sameSite)"
        " VALUES(?,?,'.example.com','/',4102444800500,1,1,1)",
        (name, value),
    )
    database.commit()


def open_wal(path: Path, schema: str) -> sqlite3.Connection:
    database = sqlite3.connect(path)
    database.execute("PRAGMA journal_mode = WAL")
    database.execute("PRAGMA wal_autocheckpoint = 0")
    database.executescript(schema)
    return database


def write_pair(folder: str, name: str, schema: str, add) -> None:
    """`live` keeps its newest row in the log only. `idle` is closed and has no log."""
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / name
        database = open_wal(source, schema)
        add(database, "settled", "fixture-settled")
        database.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        add(database, "newest", "fixture-newest")
        live = FIXTURES / f"{folder}-live"
        live.mkdir(exist_ok=True)
        shutil.copyfile(source, live / name)
        shutil.copyfile(f"{source}-wal", live / f"{name}-wal")
        database.close()
        idle = FIXTURES / f"{folder}-idle"
        idle.mkdir(exist_ok=True)
        shutil.copyfile(source, idle / name)
        assert not Path(f"{source}-wal").exists()


write_pair("chromium", "Cookies", CHROMIUM_SCHEMA, lambda db, n, v: add_chromium(db, n, v, ".example.com"))
write_pair("firefox", "cookies.sqlite", FIREFOX_SCHEMA, add_firefox)
