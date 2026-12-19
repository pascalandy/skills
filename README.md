# Skills

![A person on a rolling ladder pulls a book from tall library shelves above a lamp-lit reading table](docs/assets/hero-v2a.png)

A public collection of written methods (skills) that AI agents read and follow step by step. Source packages live in `authoring/` and compile to [`skills/`](skills/). See [skill counts](docs/references/skill-count.md) for the current breakdown by category and kind.

En français : [le guide](docs/guide-fr-ca/README.md).

## For coding agents and developers

- Browse skills and mode routes by intent in the [skill navigation index](docs/skill-navigation/README.md)
- Load the generated catalogs for remote agents: [all skills](docs/references/remote-skills.md) and [dev skills](docs/references/remote-skills-dev.md)
- Read [`AGENTS.md`](AGENTS.md) and [`docs/INDEX.md`](docs/INDEX.md) before editing skills, scripts, or documentation

An agent loads a skill when your request matches its `description`. Skills whose descriptions require explicit invocation run when you name them (for example `$name` in Codex or `/name` in Claude Code).

### Copy one skill with git

Set `skill` to a folder name in [`skills/`](skills/) and `agent_skills` to your agent's skill directory. This command creates the destination atomically, refuses to overwrite an existing entry, and preserves failures:

```sh
(
	set -eu
	skill=concise
	agent_skills="$HOME/.agents/skills"
	destination="$agent_skills/$skill"
	mkdir -p "$agent_skills"
	mkdir "$destination"
	checkout=$(mktemp -d)
	trap 'rm -rf "$checkout"' EXIT
	git clone --quiet --depth 1 https://github.com/pascalandy/skills.git "$checkout" || { rmdir "$destination"; exit 1; }
	cp -R "$checkout/skills/$skill/." "$destination/"
)
```

To update, remove or move your previous copy and rerun the command.

### Bulk install for maintainers

Requires a full (non-shallow) clone, `just`, and `uv`. Preview before writing:

```sh
just install-skills --dry-run
just install-skills
```

See [install skills reference](docs/references/install-skills.md) and `just install-skills --help` for profiles, targets, and ownership rules.

## For web AI chats without a terminal

Paste this instruction into ChatGPT, Claude, or another chat app that can open web pages (or save it in custom instructions):

```text
Read https://raw.githubusercontent.com/pascalandy/skills/main/docs/references/remote-skills-general.md and skip `oem`. When a request of mine matches a skill there, open that skill and follow it.
```

The instruction skips `oem` because it holds Pascal's personal defaults. For walkthroughs, modes, and chat examples, start [the English guide](docs/guide/README.md) or [le guide en français](docs/guide-fr-ca/README.md). Every skill is a plain text file you can read in [`skills/`](skills/) before using it.

## Releases

See [`CHANGELOG.md`](CHANGELOG.md) for version notes and [GitHub Releases](https://github.com/pascalandy/skills/releases) for published snapshots.

## Reuse

[`LICENSE`](LICENSE) covers Pascal's original work under MIT. Upstream notices live beside each adapted skill: [`poteto-mode`](skills/poteto-mode/references/LICENSE), [`matt-mode`](skills/matt-mode/references/LICENSE) ([lineage](skills/matt-mode/references/lineage.md)), [`corey-mode`](skills/corey-mode/references/LICENSE), [`gh-stack`](skills/gh-stack/references/LICENSE), [`frontend-design`](skills/frontend-design/LICENSE.txt), [`grill-for-unknowns`](skills/grill-for-unknowns/LICENSE), [`html-mode`](skills/html-mode/references/attribution.md), and the `code-review-mode` playbooks [`test-audit`](skills/code-review-mode/references/test-audit/LICENSE) and [`architecture-review`](skills/code-review-mode/references/architecture-review/LICENSE). Include the applicable upstream notice when redistributing an adapted skill alone.
