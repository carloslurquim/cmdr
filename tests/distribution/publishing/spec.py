"""Checks for the PyPI publishing helper."""

from __future__ import annotations

import os

from publish_pypi import twine_env


def check_twine_uses_token() -> None:
    env = twine_env("pypi-token")
    assert env["TWINE_USERNAME"] == "__token__"
    assert env["TWINE_PASSWORD"] == "pypi-token"
    assert env["PATH"] == os.environ["PATH"]
