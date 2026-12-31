#!/usr/bin/env python3
"""Run every suite and print one line each. Exit code 0 only if all pass.

    python tests/run_all.py

Needs: Python 3.8+, Playwright with a Chromium (pip install playwright pillow; playwright install chromium),
Node.js (the build check) and Pillow. Set HELIX_CHROME to use a browser you already have.
"""
import glob, os, re, subprocess, sys, time

here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
suites = [("build is up to date", [sys.executable, os.path.join(root, "build", "build.py"), "--check"])]
suites += [(os.path.basename(f)[5:-3].replace("_", " "), [sys.executable, f]) for f in sorted(glob.glob(os.path.join(here, "test_*.py")))]
report = None
if "--report" in sys.argv:
    i = sys.argv.index("--report")
    report = sys.argv[i + 1]
    del sys.argv[i:i + 2]
only = sys.argv[1:]
rows = []
failed = 0
for name, cmd in suites:
    if only and not any(o in name or o in cmd[-1] for o in only):
        continue
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=here)
    out = r.stdout + r.stderr
    m = re.findall(r"(\d+/\d+ checks passed|cases: .*differences: \d+|OK: .*)", out)
    ok = r.returncode == 0
    failed += not ok
    rows.append((name, ok, time.time() - t0, (m[-1] if m else "").replace("|", "/")))
    print("%-4s %-38s %5.1fs  %s" % ("PASS" if ok else "FAIL", name, time.time() - t0, m[-1] if m else ""))
    if not ok:
        print("\n".join("     " + l for l in out.strip().split("\n")[-15:]))
if report:
    """A plain record of this run: what was tested, with what, and the result of each suite."""
    import datetime, platform
    sys.path.insert(0, here)
    from common import _launch
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _launch(p)
        browser = b.version
        b.close()
    git = lambda *a: subprocess.run(["git"] + list(a), capture_output=True, text=True, cwd=root).stdout.strip()
    checks = [tuple(int(x) for x in re.match(r"(\d+)/(\d+) checks", r[3]).groups()) for r in rows if re.match(r"\d+/\d+ checks", r[3])]
    with open(report, "w", encoding="utf-8") as fh:
        fh.write("# Test record: Helix %s\n\n" % open(os.path.join(root, "VERSION")).read().strip())
        fh.write("- **Result:** %d of %d suites passed, %d of %d checks\n- **Commit:** %s%s\n- **When:** %s UTC\n- **With:** Chromium %s, Python %s, %s\n\n| Suite | Result | Checks | Seconds |\n|---|---|---|---|\n"
                 % (sum(r[1] for r in rows), len(rows), sum(c[0] for c in checks), sum(c[1] for c in checks), git("rev-parse", "--short", "HEAD") or "not in git", " with uncommitted changes" if git("status", "--porcelain", "-uno") else "",
                    datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M"), browser, platform.python_version(), platform.system()))
        fh.write("".join("| %s | %s | %s | %.1f |\n" % (r[0], "pass" if r[1] else "FAIL", r[3], r[2]) for r in rows))
print("\nAll suites passed." if not failed else "\n%d suite(s) failed." % failed)
sys.exit(1 if failed else 0)
