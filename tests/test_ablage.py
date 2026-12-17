"""2.13: SQLite storage – rows per model, only changed rows written, reload gives the same database."""

from custom_components.p6_companion.ablage import Ablage, db_of, rows_of


def test_ablage_roundtrip_and_delta(tmp_path) -> None:
    db = {"next_uid": 3, "models": {"1": {"name": "A", "x": [1, 2]}, "2": {"name": "B"}}, "geo": {"k": [1.0, 2.0]}}
    assert db_of(rows_of(db)) == db
    a = Ablage(str(tmp_path / "x" / "p6.db"))
    assert not a.exists()
    assert a.save(rows_of(db), True) == 4
    assert a.exists()
    assert a.save(rows_of(db)) == 0                     # nothing changed → nothing written
    db["models"]["2"]["name"] = "C"
    del db["models"]["1"]
    assert a.save(rows_of(db)) == 2                     # one changed, one removed
    a.close()
    b = Ablage(str(tmp_path / "x" / "p6.db"))
    assert b.exists() and b.load() == db
    b.close()
