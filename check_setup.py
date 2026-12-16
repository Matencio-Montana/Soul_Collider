"""Check that this computer has the pinned stack. Run: uv run --locked python check_setup.py"""
import platform
import sys
import tomllib
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).parent


def find_problems():
    problems = []
    want = (ROOT / ".python-version").read_text().strip()
    have = platform.python_version()
    print(f"python {have}")
    if have != want:
        problems.append(f"python is {have}, expected {want}")

    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    for pin in project["project"]["dependencies"] + project["dependency-groups"]["dev"]:
        name, want = pin.split("==")
        try:
            have = version(name)
        except PackageNotFoundError:
            have = "missing"
        print(f"{name} {have}")
        if have != want:
            problems.append(f"{name} is {have}, expected {want}")
    return problems


if __name__ == "__main__":
    found = find_problems()
    if found:
        print("\nNOT OK. Run: uv sync --locked\n- " + "\n- ".join(found))
        sys.exit(1)
    print("\nOK: this computer matches the pinned stack.")
