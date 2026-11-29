#!/usr/bin/env python3
"""Entry point for the make.fun news-image-20261128 competition.

Runs draw.py in a try/except, then guarantees the file that ships is exactly the
committed bytes: if entry.png is missing or its sha256 differs from
entry-committed.png, the committed copy is restored. The final file is also
copied to /output/entry.png when that directory exists. Always exits 0 and never
touches the network.
"""
import hashlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "entry.png"
COMMITTED = ROOT / "entry-committed.png"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def report(msg):
    print(msg)


def main():
    try:
        sys.path.insert(0, str(ROOT))
        import draw
        draw.build()
    except Exception as exc:  # no Pillow, no fonts, anything: the copy stands
        report(f"main: draw did not finish ({type(exc).__name__}: {exc}); using committed bytes")

    try:
        if not ENTRY.exists():
            report("main: entry.png missing; restoring entry-committed.png")
            ENTRY.write_bytes(COMMITTED.read_bytes())
        elif not COMMITTED.exists():
            report("main: no committed copy present; keeping the drawn file")
        elif sha256(ENTRY) != sha256(COMMITTED):
            report("main: drawn bytes differ from the committed copy; restoring committed")
            ENTRY.write_bytes(COMMITTED.read_bytes())
    except Exception as exc:
        report(f"main: restore skipped ({type(exc).__name__}: {exc})")

    targets = []
    if Path("/output").is_dir():
        targets.append(Path("/output"))
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        targets.append(Path(env_dir))
    for target in targets:
        try:
            target.mkdir(parents=True, exist_ok=True)
            (target / "entry.png").write_bytes(ENTRY.read_bytes())
            report(f"main: wrote {target / 'entry.png'}")
        except Exception as exc:
            report(f"main: could not write to {target} ({type(exc).__name__}: {exc})")

    try:
        report(f"main: entry.png {ENTRY.stat().st_size} bytes sha256 {sha256(ENTRY)}")
    except Exception as exc:
        report(f"main: entry.png unreadable ({type(exc).__name__}: {exc})")


if __name__ == "__main__":
    try:
        main()
    except BaseException as exc:  # last line of defence: never a nonzero exit
        report(f"main: unexpected {type(exc).__name__}: {exc}")
    sys.exit(0)
