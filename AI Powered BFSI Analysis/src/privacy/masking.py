"""Identifier masking for anything rendered through an interface.

CLAUDE.md S3/S8: account numbers/identifiers must be masked (e.g.
XXXX-XXXX-1234) wherever they reach a UI or API rather than shown raw.
"""

from __future__ import annotations


def mask_identifier(value: str, visible_suffix: int = 4) -> str:
    """Replace every character except the last ``visible_suffix`` with ``X``.

    If ``value`` is no longer than ``visible_suffix``, it is masked in full -
    a short identifier is never left fully exposed just because it has too
    few characters to leave a suffix.
    """
    if len(value) <= visible_suffix:
        return "X" * len(value)
    return "X" * (len(value) - visible_suffix) + value[-visible_suffix:]
