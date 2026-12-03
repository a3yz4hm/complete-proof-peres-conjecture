#!/usr/bin/env python3
"""Write or check portable SHA-256 checksums for this research companion."""
import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".venv", "__pycache__", "build", ".git"}


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest = ROOT / "SHA256SUMS"
    if args.check:
        failures = []
        for row in manifest.read_text().splitlines():
            expected, name = row.split("  ", 1)
            path = ROOT / name
            if not path.is_file() or digest(path) != expected:
                failures.append(name)
        if failures:
            print("Checksum failures: " + ", ".join(failures))
            return 1
        print("All archived file checksums match.")
        return 0
    files = sorted(p for p in ROOT.rglob("*") if p.is_file() and p != manifest
                   and not (set(p.relative_to(ROOT).parts) & EXCLUDED)
                   and p.suffix != ".pyc")
    manifest.write_text("".join(f"{digest(p)}  {p.relative_to(ROOT).as_posix()}\n" for p in files))
    print(f"Wrote checksums for {len(files)} files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
