"""Write dist/AGENTS.block.md from skills/autoresearch/SKILL.md."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "autoresearch" / "SKILL.md"
BLOCK = ROOT / "dist" / "AGENTS.block.md"
HEADER = (
    "<!-- autoresearch-skill: paste into AGENTS.md, CLAUDE.md or your agent's rules file. -->\n"
    "<!-- Generated from skills/autoresearch/SKILL.md; do not edit by hand. -->\n\n"
)


def render() -> str:
    text = SKILL.read_text(encoding="utf-8")
    if text.startswith("---"):
        text = text.split("---", 2)[2]
    body = text.strip().replace(
        "# Autoresearch loop with `ars`", "## Autoresearch loop with `ars`", 1
    )
    body = body.replace("\n## ", "\n### ").replace("\n### Autoresearch", "\n## Autoresearch")
    return HEADER + body + "\n"


def main() -> int:
    content = render()
    if "--check" in sys.argv:
        current = BLOCK.read_text(encoding="utf-8") if BLOCK.exists() else ""
        if current != content:
            print("dist/AGENTS.block.md is stale; run python scripts/build_agents_block.py")
            return 1
        return 0
    BLOCK.parent.mkdir(exist_ok=True)
    BLOCK.write_text(content, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
