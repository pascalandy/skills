# Install skills reference

`just install-skills` installs public skills, private packages from `skills-private/authoring/`, `commands/*.md`, and (when a private root exists) seven instruction files into local agent directories.

Run `just install-skills --help`, `just sync --help`, and `uv run scripts/sync_private.py --help` for profiles, target directories, flags, exit codes, lock behavior, and cache-only leftover pruning.

## Agent instructions

When the private root exists, `just install-skills` copies two masters from `<private-root>/authoring/integrations/fleet/references/` and writes a Claude wrapper:

| Source | Destination |
|---|---|
| `AGENTS-HARNAIS.md` | `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.pi/agent/AGENTS.md`, `~/.config/opencode/AGENTS.md`, `~/.gemini/GEMINI.md` |
| `AGENTS-PROJECTS.md` | `<projects>/AGENTS.md` |
| `@AGENTS.md` plus newline | `<projects>/CLAUDE.md` |

`<projects>` is the parent of the resolved private root. Both `mac` and `linux` profiles install all seven files and create missing parent directories even for absent harnesses. Grok reads `~/.claude/CLAUDE.md`, so no `~/.grok/AGENTS.md` is created.

- Without a private root, instruction files stay untouched. With a private root, either missing master fails before any write. Standalone `just install-skills` uses the local clone offline; `just sync` pulls first
- Destination symlinks (including dangling ones) become regular files; directories conflict and stop the run. Changed destinations back up to `~/.cache/agents-instructions/`, keeping the five newest backups per path. A failed backup aborts that file's replacement
- Reports list paths and actions only, never file contents. Edit the masters in a `skills-private` worktree and PR

## Commands

- T3 runs Antigravity with a config folder whose `skills` links to `~/.gemini/config/skills`; `~/.gemini/skills` and `~/.agents/skills` serve the standalone CLI only
- A command sharing a skill name stops the install because Claude Code hides the command and Codex/Antigravity share one folder (`scripts/tests/test_commands.py` catches clashes with public skills)
- Pi and OpenCode expand `$1`, `$2`, and similar placeholders inside words (turning `$2nd-pass` into `nd-pass`); `test_commands.py` rejects digit-letter sequences

## Private skills and local recipes

- `pascalandy/skills-private` clones once per machine at `skills-private/` beside the main `skills` checkout; worktrees share that clone. Packages under `authoring/` install; `skill_archived/` never installs
- Edit private skills in a worktree of `skills-private` and open a PR there, never in the `skills-private/` clone
- `justfile` optionally imports `~/.config/skills/local.just` (outside git) for machine-specific recipes such as fleet merge and deploy

## Ownership and visibility changes

- The installer keeps no state file. It owns every name git history ever added under `skills/`, `commands/`, former `authoring/commands/`, uncommitted compiled `skills/`, and `skills-private`'s `authoring/` history. Shallow clones are refused because they hide retired names
- Owned names disappear from targets once no source provides them. Unowned entries (such as `~/.claude/skills/synced/`) stay untouched. Installed copies are overwritten on apply
- A name present in both public and private trees stops preview and apply. To make a public skill private, merge its removal from `authoring/` first, then add it to `skills-private/authoring/`. To promote a private skill, remove it from `skills-private/authoring/` right before merging its addition to `authoring/`

## Related

- [Script conventions](script-conventions.md)
- [Publish a release](../how-to/release.md)
