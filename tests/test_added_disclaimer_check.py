"""Hook for scripts/check-added-disclaimers.mjs (owner, 2026-10-13): planted phrases must fail, a clean
diff must pass, and lines added on this branch vs origin/main (when that ref exists) must be clean."""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check-added-disclaimers.mjs"
NODE = shutil.which("node")


@pytest.mark.skipif(NODE is None, reason="node not installed (the Forgejo disclaimer-check workflow still runs it)")
def test_checker_self_test():
    r = subprocess.run([NODE, str(SCRIPT), "--self-test"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_added_lines_vs_origin_main():
    has_base = subprocess.run(["git", "rev-parse", "--verify", "-q", "origin/main"], cwd=ROOT, capture_output=True).returncode == 0
    if not has_base:
        pytest.skip("origin/main not fetched")
    r = subprocess.run([NODE, str(SCRIPT), "--base", "origin/main"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
