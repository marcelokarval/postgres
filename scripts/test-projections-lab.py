#!/usr/bin/env python3
"""Run the isolated PGlite projection investigation; no external DSN accepted."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
script = root / 'database/candidates/projections/lab.mjs'
result = subprocess.run(['node', str(script)], cwd=root, check=False)
sys.exit(result.returncode)
