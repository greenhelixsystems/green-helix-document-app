#!/usr/bin/env python3
"""Rebuild this example: a presentation made with Slide blocks (Helix 1.5).

    python examples/research-report/make.py

Writes Spring-Season-Plan_v1.helix.html. All content is invented; the id and time are fixed for reproducible output.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "..", "..", "tools", "helix.py")
r = subprocess.run([sys.executable, "-I", TOOL, "build", "spec.json", "Spring-Season-Plan_v1.helix.html", "--now", "2026-12-18T18:00:00Z"],
                   capture_output=True, text=True, cwd=HERE)
print(r.stdout + r.stderr, end="")
sys.exit(r.returncode)
