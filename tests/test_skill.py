from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_agents_block_matches_skill():
    script = ROOT / "scripts" / "build_agents_block.py"
    result = subprocess.run(
        [sys.executable, str(script), "--check"], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout


def test_skill_is_small():
    words = len((ROOT / "skills" / "autoresearch" / "SKILL.md").read_text("utf-8").split())
    assert words < 1000
