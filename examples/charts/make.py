#!/usr/bin/env python3
"""Rebuild this example: a report made with Chart blocks (Helix 1.6).

    python examples/charts/make.py

Writes Garden-Year-in-Charts_v1.helix.html. All numbers are invented; the id and time are fixed for reproducible output.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "..", "tools", "helix.py")
r = subprocess.run([sys.executable, "-I", TOOL, "build", "spec.json", "Garden-Year-in-Charts_v1.helix.html", "--now", "2026-12-31T18:00:00Z"],
                   capture_output=True, text=True, cwd=HERE)
print(r.stdout + r.stderr, end="")
sys.exit(r.returncode)
