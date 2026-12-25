"""Do the whole weather step in one go: key, download, notebook, tests, and optionally commit and push.

Run: uv run python scripts/setup_weather.py          (add --push to commit and push when everything passes)
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".env"
NOTEBOOK = "notebooks/weather_eda.ipynb"
KEY_LINE = re.compile(r"^\s*WEATHER_API_KEY\s*=.*$", re.M)


def saved_key() -> str:
    if not ENV.exists():
        return ""
    match = KEY_LINE.search(ENV.read_text(encoding="utf-8-sig"))
    value = match.group().split("=", 1)[1].strip().strip("\"'") if match else ""
    return "" if value == "your_key_here" else value


def save_key(key: str) -> None:
    source = ENV if ENV.exists() else ROOT / ".env.example"
    text = source.read_text(encoding="utf-8-sig")
    line = f"WEATHER_API_KEY={key}"
    text = KEY_LINE.sub(lambda _: line, text, count=1) if KEY_LINE.search(text) else f"{line}\n{text}"
    ENV.write_text(text, encoding="utf-8")


def ask_for_key() -> None:
    print("Free key: https://www.visualcrossing.com/sign-up (then open your Account page)")
    key = input("Paste your key and press Enter: ").strip()
    if not key:
        sys.exit("No key entered. Run this again when you have one.")
    save_key(key)


def run(title: str, *command: str) -> None:
    print(f"\n== {title}", flush=True)
    if subprocess.run(command, cwd=ROOT, env=os.environ).returncode:
        sys.exit(f"\nFAILED at: {title}. Copy the lines above and send them.")


def commit_and_push() -> None:
    ignored = subprocess.run(["git", "check-ignore", "-q", ".env"], cwd=ROOT).returncode == 0
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", ".env"], cwd=ROOT, capture_output=True)
    if not ignored or tracked.returncode == 0:
        sys.exit("STOPPED: .env is not protected by .gitignore, so nothing was committed.")
    run("Stage changes", "git", "add", "-A")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
        run("Commit", "git", "commit", "-m", "Add CSV output and keyed weather source")
    run("Push", "git", "push")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--push", action="store_true", help="commit and push if every step passes")
    p.add_argument("--new-key", action="store_true", help="replace the saved key")
    args = p.parse_args()
    if args.new_key or not saved_key():
        ask_for_key()
    py = sys.executable
    run("Download weather", py, "scripts/fetch_weather.py")
    run(
        "Run the notebook",
        *(py, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace", NOTEBOOK),
    )
    run("Run the tests", py, "-m", "pytest", "-q")
    if args.push:
        commit_and_push()
    print("\nALL DONE")


if __name__ == "__main__":
    main()
