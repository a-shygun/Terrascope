"""Shared test setup: isolated user data, compiled catalogues, and offline fakes."""

from __future__ import annotations

import importlib.metadata
import io
import json
import os
import socket
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import pytest


# Set these before any Terrascope module is imported. Tests should not read or
# write the user's configuration and cache, or depend on the machine's locale.
_SANDBOX = Path(tempfile.mkdtemp(prefix="terrascope-tests-"))
os.environ["XDG_CONFIG_HOME"] = str(_SANDBOX / "config")
os.environ["XDG_CACHE_HOME"] = str(_SANDBOX / "cache")
os.environ["terrascope_OFFLINE"] = "1"
os.environ.pop("terrascope_CONFIG", None)
os.environ.pop("terrascope_LOCALE_DIR", None)

ROOT = Path(__file__).resolve().parents[1]
LOCALE = ROOT / "src" / "terrascope" / "locale"


def _compile_catalogues() -> None:
    """Compile .mo build outputs when missing, so fresh checkouts can test."""
    try:
        from babel.messages.mofile import write_mo
        from babel.messages.pofile import read_po
    except ImportError:
        return
    for po in LOCALE.glob("*/LC_MESSAGES/terrascope.po"):
        mo = po.with_suffix(".mo")
        if mo.exists() and mo.stat().st_mtime >= po.stat().st_mtime:
            continue
        with open(po, "rb") as source:
            catalog = read_po(source)
        with open(mo, "wb") as target:
            write_mo(target, catalog)


_compile_catalogues()


class _FakeResponse(io.BytesIO):
    def __init__(self, body, url: str) -> None:
        if not isinstance(body, (bytes, bytearray)):
            body = json.dumps(body).encode("utf-8")
        super().__init__(bytes(body))
        self.url = url
        self.status = 200
        self.headers = {}

    def getcode(self) -> int:
        return self.status

    def geturl(self) -> str:
        return self.url


class _NetworkGuard:
    """Block unregistered HTTP requests and return canned responses on demand."""

    def __init__(self) -> None:
        self.responses: dict[str, object] = {}
        self.calls: list[str] = []

    def __call__(self, request, *args, **kwargs):
        url = request.full_url if isinstance(request, urllib.request.Request) else str(request)
        self.calls.append(url)
        for prefix, response in self.responses.items():
            if url.startswith(prefix):
                if isinstance(response, BaseException):
                    raise response
                return _FakeResponse(response, url)
        raise urllib.error.URLError("network disabled in tests")


NETWORK = _NetworkGuard()
urllib.request.urlopen = NETWORK


@pytest.fixture(autouse=True)
def _reset_active_color_manager():
    """Do not let a fake ColorManager.setup() leak into later UI tests."""
    try:
        from terrascope.core.ui import colors
    except ImportError:
        yield
        return
    colors.ACTIVE = None
    yield
    colors.ACTIVE = None


def _no_sockets(self, *args, **kwargs):
    raise OSError("network disabled in tests")


socket.socket.connect = _no_sockets


@pytest.fixture(autouse=True)
def _reset_network():
    NETWORK.responses.clear()
    NETWORK.calls.clear()
    yield
    NETWORK.responses.clear()


@pytest.fixture
def fake_http():
    """Register fake_http.responses[url_prefix] and inspect fake_http.calls."""
    return NETWORK


@pytest.fixture
def cache_dir():
    """The isolated cache directory resolved by Terrascope's config module."""
    from terrascope.core import config

    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return config.CACHE_DIR


class FakeWindow:
    """Minimal curses window that records drawn text in a character grid."""

    def __init__(self, height: int = 40, width: int = 120) -> None:
        self.height = height
        self.width = width
        self.keys: list[int] = []
        self.erase()

    def addnstr(self, y, x, text, n, attributes=0):
        if not 0 <= y < self.height:
            return
        for offset, char in enumerate(str(text)[: max(0, n)]):
            column = x + offset
            if 0 <= column < self.width:
                self.cells[y][column] = char
                self.attrs[y][column] = attributes

    def addstr(self, y, x, text, attributes=0):
        self.addnstr(y, x, text, len(str(text)), attributes)

    def erase(self):
        self.cells = [[" "] * self.width for _ in range(self.height)]
        self.attrs = [[0] * self.width for _ in range(self.height)]

    clear = erase

    def getmaxyx(self):
        return self.height, self.width

    def getch(self):
        return self.keys.pop(0) if self.keys else -1

    def refresh(self):
        pass

    def clearok(self, flag):
        pass

    def keypad(self, flag):
        pass

    def nodelay(self, flag):
        pass

    def lines(self) -> list[str]:
        return ["".join(row) for row in self.cells]

    def text(self) -> str:
        return "\n".join(line.rstrip() for line in self.lines())


@pytest.fixture
def fake_window():
    return FakeWindow()


@pytest.fixture
def colors():
    from terrascope.core.ui import ColorManager

    return ColorManager()


@pytest.fixture
def sample_places():
    """Place records in the shape returned by mapdata.load_places()."""
    return [
        (139.75, 35.69, "Tokyo", True, 35_676_000, "Japan"),
        (-73.98, 40.75, "New York", False, 19_040_000, "United States of America"),
        (-46.63, -23.55, "São Paulo", False, 18_845_000, "Brazil"),
        (126.998, 37.568, "Seoul", True, 9_796_000, "South Korea"),
        (2.35, 48.86, "Paris", True, 9_904_000, "France"),
        (-1.08, 53.96, "York", False, 153_717, "United Kingdom"),
        (151.21, -33.87, "Sydney", False, 4_630_000, "Australia"),
    ]


class FakeDist:
    def __init__(self, name: str) -> None:
        self.metadata = {"Name": name}


class FakeEntryPoint:
    """Small test stand-in for importlib.metadata.EntryPoint."""

    def __init__(self, name: str, target, dist: str = "terrascope-demo") -> None:
        self.name = name
        self._target = target
        self.dist = FakeDist(dist)

    def load(self):
        if isinstance(self._target, Exception):
            raise self._target
        return self._target


@pytest.fixture
def fake_entry_point():
    return FakeEntryPoint


@pytest.fixture
def entry_points(monkeypatch):
    """Serve fake plugin entry points and reset the plugin registry."""
    from terrascope.core import plugins

    table: dict[str, list[FakeEntryPoint]] = {}

    def fake_entry_points(group=None, **_):
        return list(table.get(group, []))

    monkeypatch.setattr(importlib.metadata, "entry_points", fake_entry_points)
    monkeypatch.setattr(plugins, "TAB_ORIGINS", {})
    monkeypatch.setattr(plugins, "_PLUGIN_TABS", None)
    return table
