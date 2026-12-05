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


class _Resp:
    def __init__(self, data):
        self._data = data

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def read(self):
        return b""

    async def json(self, content_type=None):
        return self._data


class _FakeFS:
    """Stand-in for the aiohttp session talking to FlareSolverr; records the commands."""

    def __init__(self):
        self.cmds: list[str] = []

    def post(self, url, json=None, timeout=None):
        self.cmds.append(json["cmd"])
        return _Resp({"status": "ok", "solution": {"status": 200, "response": "<html>ok</html>"}})


async def test_flaresolverr_session_closes_when_idle(monkeypatch) -> None:
    """The browser session is destroyed after the idle time and created again on the next need."""
    import asyncio

    from custom_components.p6_companion import fetch

    monkeypatch.setattr(fetch, "FS_IDLE_CLOSE", 0.05)
    fs = _FakeFS()
    f = Fetcher(session=fs, delays={}, flaresolverr="http://fs:8191")  # type: ignore[arg-type]

    assert await f._fs({"cmd": "request.get", "url": "https://a.example/"}) == (200, "<html>ok</html>")
    assert await f._fs({"cmd": "request.get", "url": "https://a.example/2"}) == (200, "<html>ok</html>")
    assert fs.cmds == ["sessions.create", "request.get", "request.get"]  # one session for both

    await asyncio.sleep(0.15)
    assert fs.cmds[-1] == "sessions.destroy" and fs.cmds.count("sessions.destroy") == 1
    assert f._fs_ready is False

    await f._fs({"cmd": "request.get", "url": "https://a.example/3"})
    assert fs.cmds[-2:] == ["sessions.create", "request.get"]
    await f.close_fs()  # unload closes at once and cancels the idle timer
    assert fs.cmds[-1] == "sessions.destroy" and f._fs_idle is None
    await f.close_fs()  # nothing left to close
    assert fs.cmds.count("sessions.destroy") == 2


async def test_flaresolverr_session_not_closed_while_busy(monkeypatch) -> None:
    """A request still running keeps the session; the idle time starts after the last one."""
    import asyncio

    from custom_components.p6_companion import fetch

    monkeypatch.setattr(fetch, "FS_IDLE_CLOSE", 0.05)
    fs = _FakeFS()
    f = Fetcher(session=fs, delays={}, flaresolverr="http://fs:8191")  # type: ignore[arg-type]
    gate = asyncio.Event()
    orig = f._fs_request

    async def slow(payload):
        result = await orig(payload)
        if payload["url"].endswith("slow"):
            await gate.wait()
        return result

    f._fs_request = slow  # type: ignore[method-assign]
    await f._fs({"cmd": "request.get", "url": "https://a.example/fast"})
    task = asyncio.create_task(f._fs({"cmd": "request.get", "url": "https://a.example/slow"}))
    await asyncio.sleep(0.15)
    assert "sessions.destroy" not in fs.cmds
    gate.set()
    await task
    await asyncio.sleep(0.15)
    assert fs.cmds[-1] == "sessions.destroy"
