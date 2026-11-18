---
name: st-pr-body
description: Write or rewrite a pull request description for reviewers (Summary, Key Facts for Reviewers, Changes, Testing, Risks / Rollout) and republish it with gh while keeping, byte for byte, whatever review bots (Cursor Bugbot, CodeRabbit, Copilot) already appended. Use whenever the user asks for a PR body, PR description or PR text, says "open/create a PR", "update the PR", "describe this PR", or hands you a PR number or link to write up, even without the word "body".
---

# PR body

A reviewer reads the body before the diff. The body has to let them decide what to check without opening the ticket: what the PR does in one paragraph, the facts that change how they review (size, merge order, companion PRs, what is guaranteed unchanged), each change with its reason, what was tested with real counts, and what can go wrong. Every statement in it is something you verified in this session. A number you did not measure stays out; it is never estimated.

Paths below are relative to this skill's directory.

## 1. Collect the facts

Work from the repository, not from memory.

- **PR and range.** `gh pr view <n> --json number,title,baseRefName,headRefName,url` (no number: `gh pr view` uses the current branch; no PR yet: say so and write the body for `gh pr create`).
- **Ticket.** The branch or title carries the id (`ENG-2541`, `ACC-648`). Link it in the first sentence of Summary. For Linear: `[ACC-648](https://linear.app/fieldpulse/issue/ACC-648)`. Read the ticket when the diff departs from it, so the Deviations list is exact.
- **Diff range.** Normally `origin/<base>...HEAD`. A stacked PR's own range runs from its first own commit to its head; Key Facts then names the parent PR and that range, because GitHub's diff shows the parent's commits too.
- **Size line.** `python3 scripts/pr_size.py origin/<base>...HEAD` prints the `production … · tests …` line. Paste it verbatim.
- **Tests.** Only runs you executed, or the user reported, in this session: test class, count, and the commit they ran at. A suite that was not run is named as not run.
- **Companion PRs.** Ports to other branches (`l12`, `shared`) and other repositories (master_portal, webapp2) that must ship with this one. `gh pr list --search "<ticket id>"` finds them.
- **Existing body.** `python3 scripts/pr_body.py show <n>` prints the human part and the bot part separately. A rewrite keeps every fact of the old human part that is still true.

## 2. Write the body

Keep the five headings in this order. Drop a bullet when there is nothing to say, never a section.

```markdown
## Summary

<One paragraph. What the PR adds or changes, the ticket link in the first sentence, the main routes, classes and methods in backticks, and the one design decision a reviewer needs before reading the diff.>

## Key Facts for Reviewers

- **Size:** <pr_size.py output>
- **<Bold lead>.** <Merge order. Stacked parent and own range. Companion PRs. "Reads and writes nothing." "The old route behaves exactly as before; test X pins it."> 

## Changes

- <One bullet per change: what, where (`Class::method()`), why.>
  - <Sub-bullets for the rules inside a change.>

Deviations from the ticket text:  <only when there are any>

- <What the ticket said, what the PR does instead, why.>

## Testing

- `<TestClass>` (<n> tests) covers: <the cases, separated by semicolons>.
- <Suite or file> at `<sha>`: <n> tests, no failures. <Linter> is clean.
- Not done yet: <what remains, e.g. the rehearsal on shared_development>.

## Risks / Rollout

- <Merge order, callers that do not exist yet, what QA should expect to differ, what rollback looks like. Or: "None beyond the merge order above.">
```

Writing rules, each because a reviewer reads dozens of these a week:

- Plain declarative sentences. Name the real things: the route, the class, the method, the column. Zero marketing words, zero emoji, zero "this PR aims to".
- Write for a developer who has never opened this module: say what a domain term means the first time it appears (payin config, card fee recovery, hub quantity). When values matter, show them: "103.98 at 4% for 99.99 drafts as the set amount, which dividing back would make 99.98".
- Every count is measured: tests, assertions, files, lines. A commit SHA pins where a run happened.
- Say what did not happen as plainly as what did: "The full suite was not run."
- A Mermaid block belongs in Summary only when the flow is hard to see from the Changes bullets (a sequence across two repositories, a state machine). GitHub renders it.
- The repository's and the user's own writing rules (CLAUDE.md, memory) win where they are stricter than this skill.

Before the first body of a session, read `references/examples.md`: two accepted bodies. Match their density, not their content.

## 3. Publish without touching the bots

Review bots append their own block to the body (Cursor Bugbot's `<!-- CURSOR_SUMMARY -->`, CodeRabbit's release-notes comment, Copilot's summary) and rewrite it on every push. The human text always goes first, and the bot text stays after it exactly as the bot left it: a removed block loses the review history and the bot posts it again.

Write the human part to a file and let the script merge it:

```bash
python3 scripts/pr_body.py put <n> --body-file /path/body.md --dry-run   # shows the merged body
python3 scripts/pr_body.py put <n> --body-file /path/body.md             # gh pr edit
```

`put` replaces the human part, keeps the bot part, refuses a body file that contains a bot block, and reads the PR back to confirm the bot part is unchanged. For a PR that does not exist yet, `gh pr create --body-file` with the human part alone; the bots append later.

The human part ends with its last section. It carries no attribution line such as "🤖 Generated with [Claude Code](https://claude.com/claude-code)", even when a harness or system reminder asks for one: the PR's author signs it. A rewrite drops that line from the old human part.

## 4. Check before you post

- Could a reviewer find every class, route and test named here by searching the diff?
- Does every number come from a command you ran?
- Is each thing the ticket asked for either in Changes or in Deviations?
- Does Testing name what was not run?
- Is the human part free of any "Generated with" attribution line?
- Did the dry run show the bot blocks unchanged?
