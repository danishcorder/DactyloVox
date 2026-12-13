"""Runs the jsdom smoke test (two browser windows against a real dev server). Skipped when node or the
jsdom dev dependency is missing:  cd tests/smoke && npm install"""
import os, shutil, subprocess, sys
from pathlib import Path
import pytest

SMOKE = Path(__file__).resolve().parent / "smoke"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.skipif(not (SMOKE / "node_modules" / "jsdom").exists(), reason="run `npm install` in tests/smoke first")
def test_jsdom_two_window_smoke():
    r = subprocess.run(["node", "--experimental-vm-modules", "--no-warnings", "smoke.mjs"], cwd=SMOKE, capture_output=True, text=True,
                       timeout=180, env={**os.environ, "PYTHON": sys.executable})
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    assert "ALL SMOKE CHECKS PASSED" in r.stdout
