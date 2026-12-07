#!/usr/bin/env python
"""Check that Python and the required libraries are available.

Usage:  python scripts/check_env.py
Prints the exact install command if something is missing. Exit code 0 = ready.
"""
import importlib
import os
import sys

REQUIRED = ["pandas", "numpy", "plotly", "dash"]
OPTIONAL = {"openpyxl": "needed only to read .xlsx files"}


def main():
    ok = sys.version_info >= (3, 9)
    print(f"Python {sys.version.split()[0]} " + ("OK" if ok else "- too old, need 3.9 or newer"))
    missing = []
    for name in REQUIRED:
        try:
            mod = importlib.import_module(name)
            print(f"  {name} {getattr(mod, '__version__', '')} OK")
        except ImportError:
            print(f"  {name} MISSING")
            missing.append(name)
    for name, why in OPTIONAL.items():
        try:
            importlib.import_module(name)
            print(f"  {name} OK")
        except ImportError:
            print(f"  {name} missing ({why})")
            missing.append(name)
    if missing:
        req = os.path.relpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "requirements.txt"))
        print(f"\nInstall with:  python -m pip install -r {req}")
        print("(If pip says the environment is 'externally managed', create a virtual environment first: "
              "python -m venv .venv, activate it, then run the command again.)")
    ready = ok and not [m for m in missing if m in REQUIRED]
    print("\nENV OK" if ready else "\nENV NOT READY")
    return 0 if ready else 1


if __name__ == "__main__":
    sys.exit(main())
