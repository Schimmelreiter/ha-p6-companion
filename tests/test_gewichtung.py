"""2.14: weighted features – bonus if present, penalty if missing; the points alone decide the order."""

from datetime import date

from custom_components.p6_companion import ranking

TODAY = date(2026, 12, 19)


def _v(uid: str, distanz: float = 1.0, vorlieben: dict | None = None, sedcard: dict | None = None, **extra) -> dict:
    return {"uid": uid, "sedcard": sedcard or {}, "vorlieben": vorlieben or {}, "distanz": distanz, **extra}


ANAL = "Sex|Anal"
SCHLUCKEN = "Französisch|Schlucken"


def test_weights_from_options() -> None:
    w = ranking.weights({"plus2": [ANAL], "plus3": [ANAL, SCHLUCKEN], "minus2": ["intimrasur=behaart"]})
    assert w == {ANAL: 3, SCHLUCKEN: 3, "intimrasur=behaart": -2}
    assert ranking.weights(None) == {}


def test_has_feature() -> None:
    v = _v("a", vorlieben={"Sex": ["Anal"]}, sedcard={"intimrasur": "Behaart", "piercings": ["Zunge"]})
    assert ranking.has_feature(v, ANAL)
    assert not ranking.has_feature(v, SCHLUCKEN)
    assert ranking.has_feature(v, "intimrasur=behaart")
    assert ranking.has_feature(v, "piercings=Zunge")
    assert not ranking.has_feature(v, "piercings=Nase")
    # umbrella terms (gruppen.yaml) come in lower case under "treffer"
    assert ranking.has_feature(_v("b", treffer={"koerperhaar": {"stark behaart", "behaart"}}), "koerperhaar=Behaart")
    # an offer she lists as taboo counts as not offered
    assert not ranking.has_feature(_v("c", vorlieben={"Sex": ["Anal"]}, tabu_treffer=[ANAL]), ANAL)


def test_bonus_and_penalty() -> None:
    g = {ANAL: 3, "intimrasur=behaart": -2}
    m, _ = ranking.match(_v("a", vorlieben={"Sex": ["Anal"]}, sedcard={"intimrasur": "Behaart"}), {}, g)
    assert (m.score, m.plus, m.minus) == (3, [ANAL], [])
    m, _ = ranking.match(_v("b", sedcard={"intimrasur": "Rasiert"}), {}, g)
    assert (m.score, m.plus, m.minus) == (-2, [], ["intimrasur=behaart"])  # no bonus, penalty for the lack


def test_weight_replaces_criterion() -> None:
    f = {"vorliebe_1": ANAL}
    have = _v("a", vorlieben={"Sex": ["Anal"]})
    lack = _v("b")
    assert ranking.match(have, f)[0].score == 1  # unweighted: +1 / -1
    assert ranking.match(lack, f)[0].score == -1
    assert ranking.match(have, f, {ANAL: 3})[0].score == 3  # not 4
    assert ranking.match(lack, f, {ANAL: 3})[0].score == 0  # bonus list: missing costs nothing
    assert ranking.match(lack, f, {ANAL: -3})[0].score == -3  # penalty list: not -4


def test_points_decide_order() -> None:
    # A fulfils the search, B is outside the radius but offers the triple-weighted feature (1 - 1 + 3 = 3 > 2)
    f = {"entfernung_max": 10, "alter_min": 20}
    a = _v("a", distanz=5, sedcard={"alter": 30})
    b = _v("b", distanz=15, sedcard={"alter": 30}, vorlieben={"Sex": ["Anal"]})
    assert [m.uid for m in ranking.select([a, b], f, TODAY)] == ["a", "b"]
    assert [m.uid for m in ranking.select([a, b], f, TODAY, {ANAL: 3})] == ["b", "a"]


def test_full_match_wins_tie_and_mandatory_excludes() -> None:
    f = {"entfernung_max": 10, "alter_min": 20}
    a = _v("a", distanz=20, sedcard={"alter": 30}, vorlieben={"Sex": ["Anal"]})  # 1 - 1 + 2 = 2
    b = _v("b", distanz=9, sedcard={"alter": 30})  # 2, full match
    assert [m.uid for m in ranking.select([a, b], f, TODAY, {ANAL: 2})] == ["b", "a"]
    f["pflicht_entfernung"] = True
    assert [m.uid for m in ranking.select([a, b], f, TODAY, {ANAL: 3})] == ["b"]


def test_figur_level() -> None:
    """2.14.1: the computed body type level can be weighted."""
    v = _v("a", figur="Mollig", sedcard={"figur": "kurvig"})
    assert ranking.has_feature(v, "figur=Mollig")
    assert not ranking.has_feature(v, "figur=Schlank")
    m, _ = ranking.match(v, {}, {"figur=Mollig": 3, "figur=Dick": -2})
    assert (m.score, m.plus, m.minus) == (1, ["figur=Mollig"], ["figur=Dick"])
