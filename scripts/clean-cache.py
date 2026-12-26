"""Preview ignored build caches. Never sweep tmp, source downloads or KiCad backups."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess

DOC_CACHES = {
    ".zudo-doc", "doc/.zudo-doc", "doc/.zfb", "doc/.zfb-build",
    "doc/.docusaurus", "doc/.cache-loader", "doc/build", "doc/dist",
}
PYTHON_CACHES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="delete the listed caches")
    args = parser.parse_args()
    os.chdir(Path(__file__).resolve().parents[1])
    # Collapse ignored trees so we never descend into dependencies or scratch work.
    entries = subprocess.check_output(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z"]
    )
    for entry in os.fsdecode(entries).split("\0"):
        if not entry.endswith("/"):
            continue
        path = Path(entry)
        if str(path) not in DOC_CACHES and path.name not in PYTHON_CACHES:
            continue
        if path.is_symlink() or not path.is_dir():
            continue
        print("Removing" if args.apply else "Would remove", path)
        if args.apply:
            shutil.rmtree(path)


if __name__ == "__main__":
    main()
