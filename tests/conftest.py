"""Enforce CLAUDE.md rule 5 for every unit test, not test by test.

Unit tests must neither sleep nor touch the network. Until 0.7.0 about a
dozen range tests really slept between seasons (the suite took 84 s), because
each file had to remember to patch ``time.sleep``. Tests under tests/live are
left alone: they are meant to sleep and to reach Baseball Savant.
"""

from __future__ import annotations

import socket

import pytest


@pytest.fixture(autouse=True)
def _offline_and_instant(request, monkeypatch):
    if "live" in request.node.path.parts:
        yield
        return
    monkeypatch.setattr("time.sleep", lambda *_a, **_k: None)

    def _no_network(*args, **kwargs):
        raise RuntimeError(f"unit test tried to open a network connection: {args!r}")

    monkeypatch.setattr(socket.socket, "connect", _no_network)
    yield
