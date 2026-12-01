"""SQLite persistence for structured lyric timing corrections."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Callable
from pathlib import Path
from time import time

from ..display.offsets import TRACK_OFFSET_LIMIT_MS, TrackOffsetEntry, TrackOffsetKey, TrackOffsetSnapshot

TRACK_OFFSET_DATABASE_NAME = "track_offsets.sqlite3"
TRACK_OFFSET_SCHEMA_VERSION = 3

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS track_offsets (
    track_title TEXT NOT NULL,
    track_artist TEXT NOT NULL,
    track_album TEXT NOT NULL,
    track_duration_s INTEGER NOT NULL,
    lyrics_source_id TEXT NOT NULL,
    lyrics_song_id TEXT NOT NULL,
    lyrics_digest TEXT NOT NULL,
    offset_ms INTEGER NOT NULL CHECK (offset_ms BETWEEN -{TRACK_OFFSET_LIMIT_MS} AND {TRACK_OFFSET_LIMIT_MS}),
    updated_at REAL NOT NULL,
    PRIMARY KEY (
        track_title,
        track_artist,
        track_album,
        track_duration_s,
        lyrics_source_id,
        lyrics_song_id,
        lyrics_digest
    )
) WITHOUT ROWID;
"""


def state_dir() -> Path:
    """Return the XDG state directory used for user-owned runtime state."""
    base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
    return Path(base) / "kotonoha"


def track_offset_path() -> Path:
    """Return the default SQLite path for lyric timing corrections."""
    return state_dir() / TRACK_OFFSET_DATABASE_NAME


class TrackOffsetStoreError(RuntimeError):
    """A track-offset database could not be read or written."""


class TrackOffsetStore:
    """Own SQLite schema and row conversion for track timing corrections."""

    def __init__(self, path: Path | None = None) -> None:
        """Create a storage owner without opening a database connection."""
        self._path = path

    def load(self) -> TrackOffsetSnapshot:
        """Load all valid corrections, creating the schema when needed."""
        target = self._target()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with self._connect(target) as connection:
                self._ensure_schema(connection)
                rows = connection.execute(
                    "SELECT track_title, track_artist, track_album, track_duration_s, "
                    "lyrics_source_id, lyrics_song_id, lyrics_digest, offset_ms "
                    "FROM track_offsets ORDER BY updated_at ASC"
                ).fetchall()
        except (OSError, sqlite3.Error) as exc:
            raise TrackOffsetStoreError("track offset database load failed") from exc
        entries: list[TrackOffsetEntry] = []
        identities: set[TrackOffsetKey] = set()
        for row in rows:
            try:
                key = TrackOffsetKey(
                    row[0],
                    row[1],
                    row[2],
                    _optional_duration(row[3]),
                    row[4],
                    _optional_song_id(row[5]),
                    row[6],
                )
                if key in identities:
                    continue
                identities.add(key)
                entries.append(TrackOffsetEntry(key, row[7]))
            except (TypeError, ValueError):
                # The schema constrains new writes; this keeps a manually damaged
                # row from making every valid correction unavailable at startup.
                continue
        return TrackOffsetSnapshot(tuple(entries))

    def upsert(self, entry: TrackOffsetEntry) -> None:
        """Insert or replace one validated correction without rewriting other rows."""
        if not isinstance(entry, TrackOffsetEntry):
            raise TypeError("track offset store requires a TrackOffsetEntry")
        target = self._target()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with self._connect(target) as connection:
                self._ensure_schema(connection)
                _upsert_row(connection, entry, time())
        except (OSError, sqlite3.Error) as exc:
            raise TrackOffsetStoreError("track offset database upsert failed") from exc

    def _target(self) -> Path:
        return track_offset_path() if self._path is None else self._path

    @staticmethod
    def _connect(target: Path) -> sqlite3.Connection:
        connection = sqlite3.connect(target, timeout=3.0)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _ensure_schema(connection: sqlite3.Connection) -> None:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version not in (0, 1, 2, TRACK_OFFSET_SCHEMA_VERSION):
            raise sqlite3.DatabaseError(f"unsupported track offset schema version: {version}")
        if version == 1:
            TrackOffsetStore._migrate_v1(connection)
            return
        if version == 2:
            TrackOffsetStore._migrate_v2(connection)
            return
        connection.executescript(_SCHEMA)
        if version == 0:
            connection.execute(f"PRAGMA user_version = {TRACK_OFFSET_SCHEMA_VERSION}")

    @staticmethod
    def _migrate_v1(connection: sqlite3.Connection) -> None:
        """Migrate the pre-second-normalized table without losing saved corrections."""
        _migrate_table(
            connection,
            duration_column="track_duration_ms",
            parse_duration=_legacy_duration,
            backup_table="track_offsets_v1",
        )

    @staticmethod
    def _migrate_v2(connection: sqlite3.Connection) -> None:
        """Rebuild the v2 table so the widened offset CHECK constraint takes effect."""
        _migrate_table(
            connection,
            duration_column="track_duration_s",
            parse_duration=_optional_duration,
            backup_table="track_offsets_v2",
        )


def _migrate_table(
    connection: sqlite3.Connection,
    *,
    duration_column: str,
    parse_duration: Callable[[object], int | None],
    backup_table: str,
) -> None:
    """Atomically rebuild ``track_offsets`` into the current schema version."""
    if not connection.in_transaction:
        connection.execute("BEGIN IMMEDIATE")
    rows = connection.execute(
        f"SELECT track_title, track_artist, track_album, {duration_column}, "
        "lyrics_source_id, lyrics_song_id, lyrics_digest, offset_ms, updated_at "
        "FROM track_offsets ORDER BY updated_at ASC"
    ).fetchall()
    connection.execute(f"ALTER TABLE track_offsets RENAME TO {backup_table}")
    connection.execute(_SCHEMA)
    for row in rows:
        try:
            key = TrackOffsetKey(
                row[0],
                row[1],
                row[2],
                parse_duration(row[3]),
                row[4],
                _optional_song_id(row[5]),
                row[6],
            )
            entry = TrackOffsetEntry(key, row[7])
        except (TypeError, ValueError):
            continue
        _upsert_row(connection, entry, row[8])
    connection.execute(f"DROP TABLE {backup_table}")
    connection.execute(f"PRAGMA user_version = {TRACK_OFFSET_SCHEMA_VERSION}")


def _upsert_row(connection: sqlite3.Connection, entry: TrackOffsetEntry, updated_at: float) -> None:
    """Insert or replace one validated track-offset row inside an active connection."""
    connection.execute(
        "INSERT INTO track_offsets ("
        "track_title, track_artist, track_album, track_duration_s, lyrics_source_id, "
        "lyrics_song_id, lyrics_digest, offset_ms, updated_at"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(track_title, track_artist, track_album, track_duration_s, "
        "lyrics_source_id, lyrics_song_id, lyrics_digest) DO UPDATE SET "
        "offset_ms = excluded.offset_ms, updated_at = excluded.updated_at",
        _row_values(entry, updated_at),
    )


def _row_values(entry: TrackOffsetEntry, updated_at: float) -> tuple[object, ...]:
    """Convert one validated domain entry to SQLite's non-null identity columns."""
    key = entry.key
    return (
        key.track_title,
        key.track_artist,
        key.track_album,
        -1 if key.track_duration_s is None else key.track_duration_s,
        key.lyrics_source_id,
        "" if key.lyrics_song_id is None else key.lyrics_song_id,
        key.lyrics_digest,
        entry.offset_ms,
        updated_at,
    )


def _optional_duration(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return None if value == -1 else value
    return None


def _legacy_duration(value: object) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return None if value < 0 else round(value / 1000)
    return None


def _optional_song_id(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


__all__ = [
    "TRACK_OFFSET_DATABASE_NAME",
    "TRACK_OFFSET_SCHEMA_VERSION",
    "TrackOffsetStore",
    "TrackOffsetStoreError",
    "state_dir",
    "track_offset_path",
]
