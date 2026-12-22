"""Regression: every relative link in tracked Markdown must exist (the committed
benchmark run was once silently ignored by .gitignore, breaking README links)."""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _tracked_markdown():
    try:
        out = subprocess.run(
            ["git", "ls-files", "*.md"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout.split()
    except (OSError, subprocess.SubprocessError):
        pytest.skip("git not available")
    return [ROOT / p for p in out]


def test_relative_markdown_links_resolve_to_tracked_files():
    tracked = set(
        subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.split()
    )
    broken = []
    for md in _tracked_markdown():
        for target in re.findall(r"\]\(([^)#\s]+)", md.read_text()):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path = (md.parent / target).resolve()
            rel = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else None
            if not path.exists() or (path.is_file() and rel not in tracked):
                broken.append(f"{md.relative_to(ROOT)} -> {target}")
    assert not broken, broken
