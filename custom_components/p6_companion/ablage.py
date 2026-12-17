"""SQLite storage for the coordinator's database (2.13).

Until 2.12 the whole database (several MB of JSON, mostly the models) was written as one file on every change.
Now each model is one row and the remaining top-level keys are one row each; a save writes only the rows whose
content changed, in one transaction. The previous ``.storage`` file is migrated once and left in place as a backup.
All methods block and run in the executor.
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
from typing import Any

_LOGGER = logging.getLogger(__name__)
_MODELS = "models"


def _dump(v: Any) -> str:
    return json.dumps(v, separators=(",", ":"), ensure_ascii=False, sort_keys=True)


def rows_of(db: dict[str, Any]) -> dict[str, str]:
    """Database → rows ``{key: json}``: ``m/<uid>`` per model, ``t/<key>`` per other top-level key."""
    out = {f"t/{k}": _dump(v) for k, v in db.items() if k != _MODELS}
    for uid, rec in (db.get(_MODELS) or {}).items():
        out[f"m/{uid}"] = _dump(rec)
    return out


def db_of(rows: dict[str, str]) -> dict[str, Any]:
    db: dict[str, Any] = {_MODELS: {}}
    for k, v in rows.items():
        try:
            val = json.loads(v)
        except ValueError:
            _LOGGER.warning("P6-Datenbank: unlesbare Zeile übergangen")
            continue
        if k.startswith("m/"):
            db[_MODELS][k[2:]] = val
        elif k.startswith("t/"):
            db[k[2:]] = val
    return db


class Ablage:
    def __init__(self, path: str) -> None:
        self.path = path
        self._con: sqlite3.Connection | None = None
        self._last: dict[str, str] = {}   # what the database holds (to write only changed rows)

    def _c(self) -> sqlite3.Connection:
        if self._con is None:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            con = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("PRAGMA synchronous=FULL")
            con.execute("CREATE TABLE IF NOT EXISTS rows (k TEXT PRIMARY KEY, v TEXT NOT NULL) WITHOUT ROWID")
            con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL)")
            self._con = con
        return self._con

    def exists(self) -> bool:
        if not os.path.exists(self.path):
            return False
        row = self._c().execute("SELECT v FROM meta WHERE k = 'fertig'").fetchone()
        return bool(row and row[0] == "1")

    def load(self) -> dict[str, Any]:
        self._last = dict(self._c().execute("SELECT k, v FROM rows"))
        return db_of(self._last)

    def save(self, new: dict[str, str], fertig: bool = False) -> int:
        """Write the rows (from ``rows_of``, built in the event loop) that differ from the database; returns the
        number of changed rows."""
        changed = [(k, v) for k, v in new.items() if self._last.get(k) != v]
        gone = [k for k in self._last if k not in new]
        if not changed and not gone and not fertig:
            return 0
        con = self._c()
        con.execute("BEGIN IMMEDIATE")
        try:
            con.executemany("INSERT OR REPLACE INTO rows (k, v) VALUES (?, ?)", changed)
            con.executemany("DELETE FROM rows WHERE k = ?", [(k,) for k in gone])
            if fertig:
                con.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('fertig', '1')")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
        self._last = new
        return len(changed) + len(gone)

    def checkpoint(self) -> None:
        if self._con is not None:
            self._con.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    def close(self) -> None:
        if self._con is not None:
            try:
                self._con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            finally:
                self._con.close()
                self._con = None
