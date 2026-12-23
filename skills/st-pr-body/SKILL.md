---
name: st-pr-body
description: Write or rewrite a pull request description for reviewers (Summary, Key Facts for Reviewers, Changes, Testing, Risks / Rollout) and republish it with gh while keeping, byte for byte, whatever review bots (Cursor Bugbot, CodeRabbit, Copilot) already appended. Use whenever the user asks for a PR body, PR description or PR text, says "open/create a PR", "update the PR", "describe this PR", or hands you a PR number or link to write up, even without the word "body".
---

# PR body

A reviewer reads the body before the diff. The body has to let them decide what to check without opening the ticket: what the PR does in one paragraph, the facts that change how they review (size, merge order, companion PRs, what is guaranteed unchanged), each change with its reason, which cases the tests cover, and what can go wrong.

Paths below are relative to this skill's directory.

## 1. Collect the facts

Work from the repository, not from memory.

- **PR and range.** `gh pr view <n> --json number,title,baseRefName,headRefName,url` (no number: `gh pr view` uses the current branch; no PR yet: say so and write the body for `gh pr create`).
- **Ticket.** The branch or title carries the id (`ENG-2541`, `ACC-648`). Put it alone on the first line of Summary: `Ticket: [ACC-648](https://linear.app/fieldpulse/issue/ACC-648)`. Read the ticket when the diff departs from it, so the Deviations list is exact.
- **Diff range.** Normally `origin/<base>...HEAD`. A stacked PR's own range runs from its first own commit to its head; Key Facts then names the parent PR and that range, because GitHub's diff shows the parent's commits too.
- **Size line.** `python3 scripts/pr_size.py origin/<base>...HEAD` prints the `production … · tests …` line. Paste it verbatim.
- **Tests.** Each test class the PR adds or changes, the number of tests in it, and the cases they cover, read from the test files in the diff range. Testing lists only these. Never add a line about suite runs ("I did not run the full suite", "the full suite passed"): the author runs the full suite before review, so such a line is noise or wrong.
- **Companion PRs.** The port to `shared_development` (the `-shared` PR) and PRs in other repositories (master_portal, webapp2) that must ship with this one. `gh pr list --search "<ticket id>"` finds them.
- **Existing body.** `python3 scripts/pr_body.py show <n>` prints the human part and the bot part separately. A rewrite keeps every fact of the old human part that is still true.

## 2. Write the body

Keep the five headings in this order. Drop a bullet when there is nothing to say, never a section.

```markdown
## Summary

Ticket: [<ticket id>](https://linear.app/fieldpulse/issue/<ticket id>)

<One paragraph. What the PR adds or changes, the main routes, classes and methods in backticks, and the one design decision a reviewer needs before reading the diff.>

## Key Facts for Reviewers

- **Size:** <pr_size.py output>
- **<Bold lead>.** <Merge order. Stacked parent and own range. Companion PRs. "Reads and writes nothing." "The old route behaves exactly as before; test X pins it."> 

## Changes

- <One bullet per change: what, where (`app/.../File.php::method()` (repo path)), why.>
  - <Sub-bullets for the rules inside a change.>

Deviations from the ticket text:  <only when there are any>

- <What the ticket said, what the PR does instead, why.>

## Testing

- `<TestClass>` (<n> tests) covers:
  - <one case>
  - <the next case>

## Risks / Rollout

- <Merge order, callers that do not exist yet, what QA should expect to differ, what rollback looks like. Or: "None beyond the merge order above.">
```

Write the words to the user's own writing rules, which CLAUDE.md loads. A reviewer reads dozens of these a week, so give them the values when values matter: "103.98 at 4% for 99.99 drafts as the set amount, which dividing back would make 99.98".

Name only what the reviewer can look up: the PR, the repositories, the Linear ticket and public pages. For everything else, state the fact itself in plain words:

- A doc outside those places (a vault note, a local review doc, a "Manual tests" doc, a session prompt) and the labels made up in it ("manual case 6", "finding 18", "Query1", "round 2"): write what was tested by hand and the result, or what is not done yet.
- A number from a query run only on the author's machine, such as a local database count: write the behavior it showed. A production query result stays only when the body gives the query or a link the reviewer can open.
- Local ids, local paths and local tooling details: write the record type and its role in the test.

For example, write "Tested by hand locally with `CUID()` calls in `php artisan tinker`: with the switch on, a payment number taken inside a transaction leaves the company row free", not "Manual cases 1 to 5 passed".

Before the first body of a session, read `references/examples.md`: two accepted bodies. Match their density, not their content.

## 3. Publish without touching the bots

Before you publish, run the checks in step 4 and any check the user's writing rules ask for.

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
- Can the reviewer look up every doc, label, number and query the body names? If not, replace it with the fact in plain words.
- Is each thing the ticket asked for either in Changes or in Deviations?
- Does Testing list each test class the PR adds or changes, with one case per sub-bullet?
- Is the human part free of any "Generated with" attribution line?
- Did the dry run show the bot blocks unchanged?
