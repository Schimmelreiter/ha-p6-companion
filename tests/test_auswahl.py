"""The search shows only open models: no Interessant/Besucht, Uninteressant only on request."""

from datetime import date

from custom_components.p6_companion import ranking


def _v(uid: str, **flags) -> dict:
    return {"uid": uid, "sedcard": {}, "vorlieben": {}, "distanz": 1.0, **flags}


def test_pool() -> None:
    views = [_v("a"), _v("b", interessant=True), _v("c", besucht=True), _v("d", uninteressant=True)]
    def uids(f: dict) -> list[str]:
        return sorted(m.uid for m in ranking.select(views, f, date(2026, 12, 2)))
    assert uids({}) == ["a"]
    assert uids({"auch_uninteressant": True}) == ["a", "d"]
