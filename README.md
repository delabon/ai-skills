# ai-skills

Agent skills by Sabri Taieb, installable in Claude Code (as a plugin) or in any agent through the Skills CLI.

| Skill | What it does |
| :- | :- |
| [`st-pr-body`](skills/st-pr-body/SKILL.md) | Writes a reviewer-first pull request description (Summary, Key Facts for Reviewers, Changes, Testing, Risks / Rollout) and republishes it with `gh` while keeping, byte for byte, what review bots (Cursor Bugbot, CodeRabbit, Copilot) already appended. |

## Install

### Skills CLI (any agent)

```bash
npx skills add delabon/ai-skills --skill st-pr-body -g        # global, every project
npx skills add delabon/ai-skills --skill st-pr-body           # this project only
npx skills update                                          # later, to pull changes
```

Add `-a claude-code` (or `-a cursor`, `-a codex`, ...) to pick the agent; without it the CLI asks.

### Claude Code plugin

```bash
claude plugin marketplace add delabon/ai-skills
claude plugin install ai-skills@sabri-ai-skills
```

Inside a session: `/plugin marketplace add delabon/ai-skills`, then `/plugin install ai-skills@sabri-ai-skills`. The skill is then `/ai-skills:st-pr-body`.

### Manual

Clone the repository and symlink the skill folder:

```bash
git clone https://github.com/delabon/ai-skills ~/ai-skills
ln -s ~/ai-skills/skills/st-pr-body ~/.claude/skills/st-pr-body    # Claude Code, global
```

## Use `st-pr-body`

Ask the agent for a PR description, or invoke the skill with the PR number:

```
/st-pr-body 17312
```

The agent collects the facts from the repository (diff range, measured size line, test runs from the session, companion PRs), writes the body in the five-section layout, and publishes it with the bundled script so bot blocks survive:

```bash
python3 skills/st-pr-body/scripts/pr_size.py origin/development...HEAD
# production +341 -183 in 7 files · tests +688 -76 in 3 files (total +1,029 -259)

python3 skills/st-pr-body/scripts/pr_body.py show 17312            # human part and bot part, labelled
python3 skills/st-pr-body/scripts/pr_body.py put 17312 --body-file body.md --dry-run
python3 skills/st-pr-body/scripts/pr_body.py put 17312 --body-file body.md
```

`put` replaces everything before the first bot block, keeps the bot blocks exactly as they were, refuses a body file that contains a bot block, and reads the PR back to confirm. Both scripts need only Python 3 and `gh`.

## Layout

```
ai-skills/
├── .claude-plugin/
│   ├── plugin.json         # the repository root is one Claude Code plugin named ai-skills
│   └── marketplace.json    # the marketplace sabri-ai-skills, listing that plugin
└── skills/
    └── st-pr-body/
        ├── SKILL.md
        ├── scripts/        # pr_size.py, pr_body.py
        └── references/     # examples.md: two accepted bodies
```

The Skills CLI discovers `skills/<name>/SKILL.md`; Claude Code loads the same folder through the plugin. A new skill is a new folder under `skills/`.

## Validate

```bash
claude plugin validate .
```
