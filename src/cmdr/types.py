"""Shared typing contracts for cmdr.

``P`` and ``R`` are the ``ParamSpec`` and return-type ``TypeVar`` used to
preserve the static signature of decorated functions throughout the
package. They live here so that no module needs to depend on another
module merely to obtain them.
"""

from __future__ import annotations

from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")
