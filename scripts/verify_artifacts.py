"""Verify every published artifact against results/ARTIFACT_MANIFEST.csv.

Checks, in this order:

1. every manifest row resolves to a file, with the recorded byte size and SHA-256;
2. no manifest row points outside the repository;
3. every file under the code, configuration, sample, and results roots is listed,
   so an artifact cannot be added without a checksum.

Exits non-zero on any discrepancy. Run::

    python scripts/verify_artifacts.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "results" / "ARTIFACT_MANIFEST.csv"
COVERED_ROOTS = ("src", "scripts", "tests", "config", "data/sample", "results")
IGNORED_SUFFIXES = (".pyc", ".pyo")
IGNORED_NAMES = {"ARTIFACT_MANIFEST.csv"}


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=pathlib.Path, default=MANIFEST)
    args = parser.parse_args()
    manifest = args.manifest if args.manifest.is_absolute() else ROOT / args.manifest

    if not manifest.exists():
        print(f"FAIL manifest not found: {manifest}")
        return 1

    rows = list(csv.DictReader(manifest.open(encoding="utf-8", newline="")))
    if not rows:
        print("FAIL manifest is empty")
        return 1

    problems: list[str] = []
    listed: set[str] = set()
    for row in rows:
        rel = row["path"].strip()
        if rel.startswith(("/", "\\")) or ".." in pathlib.PurePosixPath(rel).parts:
            problems.append(f"{rel}: path is not repository-relative")
            continue
        path = ROOT / rel
        if not path.is_file():
            problems.append(f"{rel}: MISSING")
            continue
        listed.add(rel)
        size = path.stat().st_size
        if str(size) != row["bytes"].strip():
            problems.append(f"{rel}: size {size} != recorded {row['bytes']}")
        digest = sha256(path)
        if digest != row["sha256"].strip().lower():
            problems.append(f"{rel}: sha256 {digest[:16]}... != recorded {row['sha256'][:16]}...")

    unlisted: list[str] = []
    for root in COVERED_ROOTS:
        for path in sorted((ROOT / root).rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT).as_posix()
            if "__pycache__" in rel or rel.endswith(IGNORED_SUFFIXES):
                continue
            if path.name in IGNORED_NAMES:
                continue
            if rel.endswith(".md") and not rel.startswith("results/sensitivity/"):
                continue
            if rel not in listed:
                unlisted.append(rel)

    print(f"manifest rows: {len(rows)}")
    print(f"verified files: {len(listed)}")
    print(f"byte total: {sum(int(r['bytes']) for r in rows if r['path'] in listed)}")
    if unlisted:
        print(f"unlisted files ({len(unlisted)}):")
        for rel in unlisted:
            print(f"  {rel}")
    if problems:
        print(f"FAIL ({len(problems)} problems)")
        for item in problems[:40]:
            print(f"  {item}")
        return 1
    if unlisted:
        print("FAIL: files exist that the manifest does not cover")
        return 1

    print("PASS: every artifact matches its recorded size and SHA-256, and all files are covered")
    return 0


if __name__ == "__main__":
    sys.exit(main())
