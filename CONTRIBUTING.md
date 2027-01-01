# Contributing to alex-agents-skills

This repo is a Claude Code plugin (`alex`). Changes here ship to every Claude Code session via the user-scope install.

## Repository layout

```
alex-agents-skills/
├── .claude-plugin/
│   ├── plugin.json          # Plugin manifest (name, version, author)
│   └── marketplace.json     # Marketplace manifest (registers the plugin)
├── skills/                  # Plugin-loaded skills. FLAT, one level deep.
│   └── <skill-name>/
│       ├── SKILL.md         # Required. Frontmatter + instructions.
│       └── references/      # Optional supporting files.
├── Product/                 # Archive — un-migrated skills (not plugin-loaded)
├── Software Development/    # Archive
├── GTM/                     # Archive
├── Data Engineering/        # Archive
├── ...                      # Other archive domains
├── Me/                      # Personal context and usage patterns
├── My Projects Skills/      # Archived project kits (not plugin-loaded) — see below
└── output/                  # Generated artifacts (gitignored where relevant)
```

Only `skills/<name>/SKILL.md` files are auto-discovered by Claude Code. Anything under domain folders is treated as documentation/source-of-truth for future migration, not a live skill.

## Adding a new skill

1. Create `skills/<kebab-name>/` (lowercase, hyphen-separated, max 64 chars).
2. Create `skills/<kebab-name>/SKILL.md` with YAML frontmatter:
   ```yaml
   ---
   description: One sentence on what the skill does and when to use it. This is what Claude reads to decide whether to invoke it.
   ---

   # Skill title

   Body — instructions, frameworks, examples.
   ```
3. Keep the body concise. Once invoked, the full SKILL.md sits in context for the rest of the session.
4. Skill names must be unique across `skills/`. There's no nested subdirectory discovery.

CI checks every skill's front matter with `scripts/lint_skill_frontmatter.py` (the `agent-tools-lint` workflow, on every pull request): `name:` must equal the folder name, and the resolved `description:` must be non-empty, at most 1,024 characters, and free of email addresses and phone numbers. Run `python3 scripts/lint_skill_frontmatter.py skills` before you open a PR.

## Editing an existing skill

1. Edit `skills/<name>/SKILL.md` directly.
2. Commit.
3. (Automatic if `scripts/install-git-hooks.sh` has been run — see [One-time setup](#one-time-setup).) Otherwise reinstall to refresh the user-scope cache: `claude plugin uninstall alex@alex-agents-skills --keep-data && claude plugin install alex@alex-agents-skills`. **`claude plugin update` is not enough** — it does nothing unless the version in `plugin.json` changes, so edits without a version bump never propagate through it.
4. Restart Claude Code sessions. Running sessions keep the skill list they started with.
4. To preview changes without committing, run Claude Code with `--plugin-dir /Users/<you>/Documents/GitHub/alex-agents-skills` — the local copy overrides the installed cache for that session.

## One-time setup

Run once per dev clone of this repo (from the dev clone, not a worktree):

```bash
git clone --branch main ~/Documents/GitHub/alex-agents-skills ~/Documents/GitHub/alex-agents-skills-release
bash scripts/install-git-hooks.sh
```

The marketplace reads `~/Documents/GitHub/alex-agents-skills-release`; it moves only when `main` moves in the dev clone; branch work is tested with `claude --plugin-dir <worktree path>`. The hooks fast-forward the release clone to the dev clone's `main` and skip (logged) when the dev clone is on another branch or the commit is in a worktree. If the release clone is missing, the hook logs `!! release clone missing` and does not reinstall. To pin an older state: `git -C ~/Documents/GitHub/alex-agents-skills-release checkout --detach <sha>`.

Installs `post-commit`, `post-merge`, and `post-rewrite` hooks in `.git/hooks/` (local, not tracked), so the plugin follows this repo whether HEAD moves by a local commit, a `git pull` of a PR merged on GitHub, or a rebase/amend. Each runs in the background, skips if the installed plugin is already at HEAD, and otherwise reinstalls it (uninstall `--keep-data` + install) — a reinstall copies the repo's current state regardless of version. Output goes to `${TMPDIR:-/tmp}/alex-agents-skills-plugin-update.log` — check it if a change doesn't seem to have propagated. Re-run the installer to upgrade existing hooks.

To remove: `rm .git/hooks/{post-commit,post-merge,post-rewrite}`. If you don't run the installer, the manual reinstall in step 3 above is required.

## Naming conventions

- Skill folder name = invocation name. `skills/cto-architect/` → `alex:cto-architect`.
- The `alex:` prefix is the plugin namespace; it's added automatically.
- Avoid collisions across `skills/`. The first migration audit (YED-32) found 3 collisions (`suppression-logic`, `signal-scoring`, `outbound-plays`) under `GTM/Growth/intent-signal-orchestration/` and `GTM/Marketing/intent-signal-orchestration/`. Both umbrellas were byte-identical (Marketing was a copy of Growth from commit `7d16627`), so the Marketing umbrella was deleted and Growth is canonical. For future collisions: if byte-identical, dedupe by deleting the copy; if truly distinct, prefix with the lower-precedence umbrella name (e.g., `marketing-foo`).
- For project-specific skills, put them in `<project>/.claude/skills/<name>/`. They get a short name (no namespace) and override any same-named plugin skill.

## Adding agents and commands

Plugin-loaded:
- `agents/<name>.md` at repo root — plugin agents. Each file must have YAML frontmatter with `name` + `description`. List the path in `.claude-plugin/plugin.json` under the `agents` array. Invoke via the Task tool with `subagent_type: alex:<agent-name>`.
- `commands/<name>.md` at repo root — plugin commands (deprecated by Anthropic; prefer skills).

`agents/` currently holds 5 agents migrated in YED-33 from loose `*-prompt.md` files: `cto-principal-architect`, `head-of-product`, `learning-coach-mentor`, `research-analyst`, `content-correspondent`. One known un-migrated prompt remains at `GTM/Sales/sales-operations/sales-strategy-consultant-prompt.md`; it lives inside an umbrella skill folder and will be promoted as part of the YED-34 umbrella audit.

## Migration policy (resolves drift from YED-25)

The "frozen forks" pattern from YED-25 — copying skills into individual project repos — is replaced by:

1. **One source of truth**: `skills/<name>/SKILL.md` in this repo.
2. **One distribution mechanism**: the `alex` plugin, installed at user scope.
3. **Project-local overrides allowed**: each project can keep skills in its own `.claude/skills/` that take precedence over the plugin version for that project only.

When porting a skill that lives both here and in a project repo, treat this repo as canonical. If a project version has diverged in ways that should be universal, port the changes back here and remove the project-local copy.

## Archiving project kits

Project-specific skills stay in their project's `.claude/` so they only fire there. To keep this repo a complete, portable copy of everything, each project's committed kit is also archived under `My Projects Skills/<project>/` — **stored, not loaded**. Only `skills/` at the repo root is auto-discovered, so nothing in the archive adds to dispatch or context.

```bash
scripts/snapshot-project-kit.sh ~/Documents/GitHub/Empire_State_Events_Pipeline_Take_3 empire-state-events
scripts/snapshot-project-kit.sh ~/Documents/GitHub/gtm-os gtm-os
```

The script copies the project's committed `.claude/{skills,commands,agents,references,hooks,scripts}` at HEAD (untracked files are never included) and writes a README recording the source commit. The project repo stays the source of truth — re-run the script after meaningful changes there so the archive doesn't drift. `My Projects Skills/_legacy/` holds earlier hand-copied snapshots, kept verbatim.

## Releasing a new version

1. Edit `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` — bump `version`.
2. Commit.
3. (Optional) `claude plugin tag` to create a `alex--v<version>` git tag.
4. Anyone with the plugin installed runs `claude plugin update alex@alex-agents-skills` (a version bump is exactly what `update` detects).

## What does NOT belong in `skills/`

- Reference material that isn't an action skill — put it in domain folders or inside the skill's own `references/` subdir.
- Project-specific skills (Empire State, gtm-os, job-hunt-system) — they live in the project's `.claude/skills/`.
- Agent prompt files — they go in `agents/` (not yet present in this repo).
- Slash commands — they go in `commands/` (deprecated; convert to a skill).

## Migration backlog

Migration is happening in waves under YED-31.

- **MVP (YED-28)** — 15 skills migrated on 2026-05-15.
- **Wave 2a — Product (YED-31)** — 23 skills migrated on 2026-05-19: 18 standalone Product skills plus 5 sub-skills promoted out of the `product-launch-orchestration` and `product-led-growth` umbrellas (`war-room-ops`, `usage-health-scorecard`, `in-app-messaging-kit`, `onboarding-blueprint`, `pql-framework`). The umbrellas' `agents/` and `commands/` subdirs are out of scope for YED-31 and remain pending under YED-34.
- **Wave 2b — Software Development (YED-31)** — 44 skills migrated on 2026-05-19: 40 standalone SD skills plus 4 sub-skills promoted out of the `technical-writing` umbrella (`doc-requirements-matrix`, `api-style-guide`, `quality-review-checklist`, `versioning-dashboard`). `Software Development/classification/` and `summarization/` (Anthropic-cookbook style external material) and `references/` (shared book/source distillations) remain in place. Several SKILL.md bodies cite `references/software-architecture-the-hard-parts/...` paths that were already not resolving relative to the SKILL.md location; consolidating those is follow-up work.
- **Wave 2c — GTM (YED-31)** — 120 skills migrated on 2026-05-19, covering CS_Post_Sale, Growth, Marketing, RevOps, Sales, and partnership-bd. Four hybrid folders that owned a SKILL.md and an inner `agents/` (or sibling sub-skills) were extracted surgically — their SKILL.md, `references/`, and content siblings moved to `skills/<name>/`; the `agents/` subdirs stayed in `GTM/` for YED-34. Folder names were renamed to match each SKILL.md's YAML `name` (notably `Sales/Sales-Methodology-Skills/Challenger Sale` → `skills/the-challenger-sale`). `GTM/Marketing/marketing-autoresearch/` (Python tool, no SKILL.md) is unchanged.
- **Wave 2d — Data Engineering (YED-31)** — 22 skills migrated on 2026-05-19. All whole-folder moves; several `architecture/` skills were renamed to match their YAML names (e.g., `lifecycle-and-principles` → `data-engineering-lifecycle-and-principles`). `Data Engineering/playbooks/`, `references/`, `retrieval/{text-to-sql,tutorials}/`, and the pipelines' `agents/`/`commands/` subdirs remain — playbooks and cookbook content aren't skills; the agents/commands are YED-34.
- **Wave 2e — Long tail (YED-31)** — 30 skills migrated on 2026-05-19 across Evals/Harness/Observability (8), Organizational Leadership (8), and Research/Financial Modeling (14). All whole-folder moves; folder names already matched YAML names everywhere.

**Total plugin skills after wave 2e:** 256.

- **Consulting suite (v0.4.0)** — 14 skills added under the `consulting-` name prefix: a single cross-linked AI/automation transformation engagement in four phases. Phase A (discovery): `boundary-setting` (SIPOC + VSM), `process-recovery` (process mining), `cost-time-baseline` (TDABC), `tacit-work-elicitation` (CIT + contextual inquiry). Phase B (diagnosis): `task-decomposition` (Autor-Levy-Murnane), `ai-suitability-scoring` (SML rubric), `automation-design` (levels of automation), `constraint-analysis` (Theory of Constraints). Phase C (plan & justify): `roadmap-sequencing` (WSJF), `benefits-case` (benefits realization + Amdahl). Phase D (specify & build safely): `behaviour-specification` (Given-When-Then + ISO 29148), `agent-contract` (Design by Contract + Hoare logic), `failure-design` (FMEA + pre-mortem), `acceptance-bar` (SLOs & error budgets). The prefix is the grouping mechanism (flat discovery means a `consulting/` subfolder would not load). Each skill cites its academic source and cross-links to the neighbouring suite steps plus existing library skills.

**Total plugin skills after the consulting suite:** 270.

**Still under domain folders after YED-31:**
- `Product/references/` (Decision_Intelligence, Jobs_to_be_Done, building-ai-powered-products), `Software Development/references/` (book distillations), `Data Engineering/references/` — shared source material; SKILL.md bodies cite these paths, but the citations don't resolve relative to the SKILL.md's location now and didn't before the migration either. Consolidation is follow-up.
- All `agents/` and `commands/` subdirs across umbrellas — YED-34.
- `Software Development/classification/`, `Software Development/summarization/`, `Data Engineering/retrieval/{text-to-sql,tutorials}/` — Anthropic-cookbook style notebooks/material, not skills.
- `Data Engineering/playbooks/` — markdown walkthroughs.
- `GTM/Marketing/marketing-autoresearch/` — Python research tool with `skills.md` (lowercase, not a SKILL.md).
