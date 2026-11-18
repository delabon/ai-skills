#!/usr/bin/env python3
"""Read and republish a pull request body while keeping the review bots' blocks.

Review bots (Cursor Bugbot, CodeRabbit, Copilot, ...) append their own block to
the PR body and update it on every push. This script splits the body into the
human part (everything before the first bot block) and the bot part (that block
and everything after it), so the human part can be rewritten without the bot
part ever changing.

    python3 pr_body.py show 17312                       # both parts, labelled
    python3 pr_body.py show 17312 --human               # only the human part (for editing)
    python3 pr_body.py put 17312 --body-file body.md --dry-run
    python3 pr_body.py put 17312 --body-file body.md    # gh pr edit, bot part kept byte for byte

`put` refuses a body file that itself contains a bot marker, so a bot block can
never be duplicated or pasted into the human part. Add `-R owner/repo` for a PR
outside the current repository and `--marker REGEX` for a bot this file does
not know yet.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

# Each marker is matched at the start of a line. Order does not matter: the
# earliest match in the body starts the bot part.
BOT_MARKERS = [
    ("Cursor Bugbot", r"<!--\s*CURSOR_SUMMARY\s*-->"),
    ("CodeRabbit", r"<!--\s*This is an auto-generated comment:[^>]*coderabbit\.ai\s*-->"),
    ("CodeRabbit", r"<!--\s*coderabbit-ai-generated"),
    ("CodeRabbit", r"##\s*Summary by CodeRabbit"),
    ("Copilot", r"<!--\s*START COPILOT"),
    ("Copilot", r"<!--\s*copilot-pull-request"),
    ("Ellipsis", r"<!--\s*ELLIPSIS_HIDDEN\s*-->"),
    ("Greptile", r"<!--\s*greptile"),
    ("Sourcery", r"<!--\s*sourcery"),
    ("Qodo", r"<!--\s*qodo"),
    ("CodeAnt", r"<!--\s*codeant"),
    ("Graphite", r"<!--\s*graphite"),
]


def gh(*args: str, repo: str | None = None) -> str:
    cmd = ["gh", *args]
    if repo:
        cmd += ["-R", repo]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def compile_markers(extra: list[str]) -> list[tuple[str, re.Pattern]]:
    patterns = [(name, re.compile(rf"^[ \t]*(?:{rx})", re.MULTILINE | re.IGNORECASE)) for name, rx in BOT_MARKERS]
    patterns += [("custom", re.compile(rf"^[ \t]*(?:{rx})", re.MULTILINE | re.IGNORECASE)) for rx in extra]
    return patterns


def split(body: str, markers: list[tuple[str, re.Pattern]]) -> tuple[str, str, list[str]]:
    """Return (human, bots, bot_names). `bots` is '' when no bot wrote anything."""
    first = None
    names: list[str] = []
    for name, rx in markers:
        for m in rx.finditer(body):
            if first is None or m.start() < first:
                first = m.start()
            if name not in names:
                names.append(name)
    if first is None:
        return body.rstrip() + "\n", "", []
    # Keep the bot part exactly as it is, from the start of its first line.
    return body[:first].rstrip() + "\n", body[first:], names


def fetch_body(pr: str, repo: str | None) -> str:
    return normalize(gh("pr", "view", pr, "--json", "body", "-q", ".body", repo=repo))


def cmd_show(args: argparse.Namespace) -> int:
    markers = compile_markers(args.marker)
    human, bots, names = split(fetch_body(args.pr, args.repo), markers)
    if args.human:
        sys.stdout.write(human)
        return 0
    if args.bots:
        sys.stdout.write(bots)
        return 0
    print("=== human part ===")
    sys.stdout.write(human)
    print(f"\n=== bot part ({', '.join(names) if names else 'none'}) ===")
    sys.stdout.write(bots)
    return 0


def cmd_put(args: argparse.Namespace) -> int:
    markers = compile_markers(args.marker)
    with open(args.body_file, encoding="utf-8") as fh:
        new_human = normalize(fh.read()).rstrip() + "\n"
    _, pasted, pasted_names = split(new_human, markers)
    if pasted:
        print(f"error: the body file contains a bot block ({', '.join(pasted_names)}). "
              "Write only the human part; the script keeps the bots' text.", file=sys.stderr)
        return 2

    current = fetch_body(args.pr, args.repo)
    _, bots, names = split(current, markers)
    merged = new_human + ("\n" + bots if bots else "")

    if args.dry_run:
        print(f"--- would set body of PR {args.pr} (bot part kept: {', '.join(names) if names else 'none'}) ---")
        sys.stdout.write(merged)
        return 0

    fd, path = tempfile.mkstemp(suffix=".md", prefix="pr-body-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(merged)
        gh("pr", "edit", args.pr, "--body-file", path, repo=args.repo)
    finally:
        os.unlink(path)

    _, bots_after, _ = split(fetch_body(args.pr, args.repo), markers)
    if bots_after.rstrip() != bots.rstrip():
        print("warning: the bot part read back differently from what was kept; check the PR.", file=sys.stderr)
        return 1
    print(f"updated PR {args.pr}; bot part kept: {', '.join(names) if names else 'none'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-R", "--repo", help="owner/repo when the PR is not in the current repository")
    ap.add_argument("--marker", action="append", default=[], metavar="REGEX",
                    help="extra line-start regex that begins a bot block (repeatable)")
    sub = ap.add_subparsers(dest="command", required=True)

    show = sub.add_parser("show", help="print the human part and the bot part")
    show.add_argument("pr", help="PR number, URL or branch")
    g = show.add_mutually_exclusive_group()
    g.add_argument("--human", action="store_true", help="print only the human part")
    g.add_argument("--bots", action="store_true", help="print only the bot part")
    show.set_defaults(func=cmd_show)

    put = sub.add_parser("put", help="replace the human part, keep the bot part")
    put.add_argument("pr", help="PR number, URL or branch")
    put.add_argument("--body-file", required=True, help="markdown file holding the new human part")
    put.add_argument("--dry-run", action="store_true", help="print the merged body instead of editing the PR")
    put.set_defaults(func=cmd_put)

    args = ap.parse_args()
    try:
        return args.func(args)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(exc.stderr or str(exc))
        return exc.returncode or 1


if __name__ == "__main__":
    sys.exit(main())
