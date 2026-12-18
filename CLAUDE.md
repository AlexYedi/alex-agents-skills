# alex-agents-skills

This repo is the `alex-agents-skills` marketplace: the core `alex` plugin (root: agents plus 21 cross-cutting skills) and eight domain plugins under `plugins/` (`alex-ai`, `alex-eng`, `alex-arch`, `alex-data`, `alex-product`, `alex-gtm`, `alex-consulting`, `alex-research`). Every repo's sessions load it from a release clone (`~/Documents/GitHub/alex-agents-skills-release`) that tracks this dev clone's `main`.

- The dev clone's checkout stays on `main`. Never switch it to another branch.
- Branch work lives in worktrees cut from `origin/main`: `git worktree add ../alex-agents-skills-wt-<name> -b alex/<name> origin/main`.
- Any skill, agent, command or manifest change goes Branch → PR → merge.
- Test a branch with `claude --plugin-dir <worktree path>`.
- After merging, `git pull` on `main` in the dev clone is what ships it (the git hooks fast-forward the release clone and reinstall the plugin).
- Why the split: with all 189 skills in one plugin, the model loaded none of the tested skills (0 of 6 runs). With 83 skills (core plus ai, eng and arch) it loaded them 6 of 6 times. Keep each project's enabled set small.
- Core is on everywhere. Domain plugins are off at user scope; a project turns one on with `claude plugin enable alex-<domain>@alex-agents-skills --scope project`.
- A skill in a domain plugin can't reach another plugin's files by relative path. Point at the other skill by name instead (for example, "`references/x.md` in the `alex:systems-thinking` skill").
- See `CONTRIBUTING.md` for setup and layout.
