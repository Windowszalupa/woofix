"""Terms of use: shown before installing and copied into the new system."""

from __future__ import annotations

from pathlib import Path

TEXT = Path(__file__).with_name("terms.txt").read_text(encoding="utf-8")
INSTALLED = "/usr/share/woofix/terms.txt"


def sections(text: str) -> list[dict]:
    """Blocks split by blank lines; a block's first line is its title."""
    out = []
    for block in text.strip().split("\n\n"):
        title, *body = block.splitlines()
        out.append({"title": title, "body": " ".join(body)})
    return out
