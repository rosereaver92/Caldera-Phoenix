"""Local path checks from the Caldera Phoenix-Long reader."""

import ctypes
import os
from pathlib import Path


class Refusal(Exception):
    """Only fixed, safe diagnostic messages reach the console or report."""


def require(ok, reason):
    if not ok:
        raise Refusal(reason)


def local(path):
    raw = os.fspath(path)
    require(
        not raw.startswith(("\\", "//")) and "://" not in raw, "Use local paths only."
    )
    p = Path(os.path.abspath(raw))
    if os.name == "nt":
        require(
            len(p.drive) == 2
            and p.drive[1] == ":"
            and ":" not in str(p)[2:]
            and ctypes.windll.kernel32.GetDriveTypeW(p.anchor) == 3,
            "Use a fixed local drive.",
        )
    for element in [*reversed(p.parents), p]:
        require(
            not element.is_symlink() and not element.is_junction(),
            "Use a direct local path.",
        )
    require(p.resolve() == p, "Redirected paths are not supported.")
    return p
