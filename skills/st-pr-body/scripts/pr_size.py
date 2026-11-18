#!/usr/bin/env python3
"""Print the PR size line used under "Key Facts for Reviewers".

    python3 pr_size.py origin/development...HEAD
    python3 pr_size.py b6841241c5..3c93031387          # a stacked PR's own range
    python3 pr_size.py origin/development...HEAD --json

Output:
    production +341 -183 in 7 files · tests +688 -76 in 3 files (total +1,029 -259)

A file counts as a test when any path segment is a test folder (Tests, tests,
test, __tests__, spec, specs, e2e, cypress, playwright) or its name has a test
suffix/prefix (FooTest.php, foo.test.ts, foo.spec.js, foo_test.go, test_foo.py,
foo_spec.rb). Everything else is production. Binary files add no lines but
still count as files.
"""
import argparse
import json
import re
import subprocess
import sys

TEST_DIRS = {"tests", "test", "__tests__", "spec", "specs", "e2e", "cypress", "playwright"}
TEST_FILE = re.compile(
    r"(Test\.php|Tests\.php|\.test\.[cm]?[jt]sx?|\.spec\.[cm]?[jt]sx?|_test\.go|_test\.py|_spec\.rb|Spec\.(kt|scala))$"
)
TEST_PREFIX = re.compile(r"^test_.*\.py$")


def is_test(path: str) -> bool:
    parts = path.split("/")
    if any(p.lower() in TEST_DIRS for p in parts[:-1]):
        return True
    name = parts[-1]
    return bool(TEST_FILE.search(name) or TEST_PREFIX.match(name))


def numstat(range_: str) -> list[tuple[int, int, str]]:
    out = subprocess.run(
        ["git", "diff", "--numstat", range_], check=True, capture_output=True, text=True
    ).stdout
    rows = []
    for line in out.splitlines():
        if not line.strip():
            continue
        added, deleted, path = line.split("\t", 2)
        rows.append((0 if added == "-" else int(added), 0 if deleted == "-" else int(deleted), path))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("range", help="git diff range, e.g. origin/development...HEAD")
    ap.add_argument("--json", action="store_true", help="print the figures as JSON instead of the line")
    args = ap.parse_args()

    totals = {"production": [0, 0, 0], "tests": [0, 0, 0]}
    for added, deleted, path in numstat(args.range):
        bucket = totals["tests" if is_test(path) else "production"]
        bucket[0] += added
        bucket[1] += deleted
        bucket[2] += 1

    p, t = totals["production"], totals["tests"]
    if args.json:
        print(json.dumps({"production": dict(zip(("added", "deleted", "files"), p)),
                          "tests": dict(zip(("added", "deleted", "files"), t))}))
        return 0

    def part(label: str, b: list[int]) -> str:
        return f"{label} +{b[0]:,} -{b[1]:,} in {b[2]} file{'s' if b[2] != 1 else ''}"

    print(f"{part('production', p)} · {part('tests', t)} (total +{p[0] + t[0]:,} -{p[1] + t[1]:,})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
