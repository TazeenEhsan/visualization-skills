#!/usr/bin/env python
"""Check that a generated dashboard app starts and works, without a browser.

Usage:  python scripts/check_app.py DASHBOARD_DIR [--timeout 45]

Steps: files present -> app.py compiles -> self-test (every chart built, with and without
filters, including an empty result) -> server starts -> page + layout + a real filter
callback respond -> no external (network) resources -> no errors in the server log.
Prints PASS/FAIL per step and ends with CHECK PASSED or CHECK FAILED (exit code 0 / 1).
"""
import argparse
import json
import py_compile
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http(url, data=None, timeout=15):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def tail(text, n=12):
    return "\n      ".join(text.strip().splitlines()[-n:])


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app_dir")
    ap.add_argument("--timeout", type=int, default=45, help="seconds to wait for the server to start")
    a = ap.parse_args()
    d = Path(a.app_dir)
    results = []

    def step(name, ok, detail=""):
        results.append(ok)
        # detail explains a failure; it is never shown for a passing step
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"\n      {detail}" if detail and not ok else ""))
        return ok

    # 1. files
    cfg_path = d / "config.json"
    missing = [f for f in ("app.py", "dbutil.py", "config.json") if not (d / f).is_file()]
    data_ok = False
    if not missing:
        try:
            data_ok = (d / json.loads(cfg_path.read_text(encoding="utf-8"))["data_file"]).is_file()
        except Exception as e:
            missing.append(f"config.json unreadable ({e})")
    if not step("required files present", not missing and data_ok,
                f"missing: {', '.join(missing) or 'data file'}"):
        print("\nCHECK FAILED")
        return 1

    # 2. compiles
    try:
        py_compile.compile(str(d / "app.py"), doraise=True)
        step("app.py compiles", True)
    except py_compile.PyCompileError as e:
        step("app.py compiles", False, str(e))
        print("\nCHECK FAILED")
        return 1

    # 3. self-test
    try:
        r = subprocess.run([sys.executable, "app.py", "--selftest"], cwd=d, capture_output=True, text=True,
                           timeout=180, encoding="utf-8", errors="replace")
        ok = r.returncode == 0 and "SELFTEST OK" in r.stdout
        step("self-test: every chart builds (filtered, unfiltered, empty)", ok,
             "" if ok else tail(r.stderr or r.stdout))
    except subprocess.TimeoutExpired:
        step("self-test: every chart builds", False, "timed out after 180 s")
    if not results[-1]:
        print("\nCHECK FAILED")
        return 1

    # 4. server
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    log = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    proc = subprocess.Popen([sys.executable, "app.py", "--port", str(port)], cwd=d, stdout=log, stderr=log,
                            env={**__import__("os").environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"})
    try:
        html, up = "", False
        t0 = time.time()
        while time.time() - t0 < a.timeout:
            if proc.poll() is not None:
                break
            try:
                code, html = http(base + "/")
                up = code == 200
                if up:
                    break
            except Exception:
                time.sleep(0.5)
        if not step(f"server starts and serves the page (port {port})", up,
                    "server exited early" if proc.poll() is not None else f"no response within {a.timeout}s"):
            log.seek(0)
            print("      server log:\n      " + tail(log.read()))
            print("\nCHECK FAILED")
            return 1

        # 5. layout + dependencies + one real callback
        try:
            _, layout = http(base + "/_dash-layout")
            _, deps_txt = http(base + "/_dash-dependencies")
            deps = json.loads(deps_txt)
            dep = next(x for x in deps if str(x.get("output", "")).startswith(".."))
            outs = [o.rsplit(".", 1) for o in dep["output"][2:-2].split("...")]
            body = {"output": dep["output"],
                    "outputs": [{"id": i, "property": p} for i, p in outs],
                    "inputs": [{"id": i["id"], "property": i["property"], "value": None} for i in dep["inputs"]],
                    "changedPropIds": []}
            code, resp = http(base + "/_dash-update-component", json.dumps(body).encode("utf-8"), timeout=60)
            payload = json.loads(resp)
            n_fig = sum(1 for _i, p in outs if p == "figure")
            ok = code == 200 and "response" in payload and n_fig > 0
            step(f"filter callback responds with {n_fig} figures", ok, "" if ok else resp[:300])
        except Exception as e:
            step("layout and filter callback respond", False, f"{type(e).__name__}: {e}")

        # 6. no external resources
        ext = re.findall(r"""(?:src|href)\s*=\s*["']https?://[^"']+""", html)
        css = " ".join(p.read_text(encoding="utf-8", errors="replace") for p in (d / "assets").glob("*.css"))
        ext += re.findall(r"""@import|url\(\s*["']?https?://""", css)
        step("no external network resources in the page or CSS", not ext, ", ".join(ext[:3]))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    # 7. server log
    log.seek(0)
    text = log.read()
    bad = "Traceback" in text
    step("no errors in the server log", not bad, tail(text) if bad else "")

    ok = all(results)
    print("\nCHECK PASSED" if ok else "\nCHECK FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
