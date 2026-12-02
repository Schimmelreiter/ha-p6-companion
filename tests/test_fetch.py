"""Fetcher: state after construction and a throttled request round trip."""

from custom_components.p6_companion.fetch import Fetcher


async def test_fetcher_state_and_throttle() -> None:
    f = Fetcher(session=None, delays={"x": 0})  # type: ignore[arg-type]
    assert f.requests == 0 and f.login == {} and f.jar == {}
    lock = await f._throttle("x")
    f._done("x", lock)
    assert f.requests == 1
    f.note_login("x", True)
    assert f.login["x"]["ok"] is True
    lock = await f._throttle("x")  # the lock was released again
    f._done("x", lock)
    assert f.requests == 2
