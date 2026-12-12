# Brigade lifecycle

Work in the skills repository under `authoring/andy/brigade-mode/`. Follow the repository's `AGENTS.md`. A brigade is a route, not a new skill. Edit the current route for a fix or setting. Create a route when the user wants a distinct workflow, for example a different division of responsibilities.

## Create a route

1. Choose an unused lowercase dish name. Check active routes, aliases and archives. Write `playbooks/<route>/<route>.md` with a double-quoted frontmatter `description`. Its first sentence tells the reader when to choose it
2. Give the entry point the inputs, shared rules, stopping condition and a short “read when” table linking each role's SOP. Put role steps in `sop/`, settings in `config.toml` and optional detail behind links. Reuse shared tools and fleet aliases. Check copied briefs, commands and links for the previous route's name
3. Link the entry point from the Routes table in `SKILL.md`. Check how the invocations in Pick the route dispatch to roles. Keep existing routes unless their retirement was requested

## Archive a route

1. Confirm which route to retire and which remains active. If this would remove the last route or strand a live run, stop and agree on the transition first
2. Find callers, tests and tools by route name and path. Move the complete route to `docs/ideas/references/<YYYY-MM-DD>-brigade-archive/sources/playbooks/<route>/` at the repository root. Preserve its last working commit in the archive's `README.md` with the reason for retirement and the successor. Move only exclusive dependencies, mirroring their paths under `sources/`. Keep shared tools active
3. Remove retired invocations, aliases and check registrations. Update the archive links in `SKILL.md` and `docs/INDEX.md` without losing earlier archives. Keep archived files outside the installed package

## Verify either change

From the repository root run `just compile-skills`, `just remote-skills` and `just check`. Validate the source package with 🧰 writing-for-agents. Inspect the generated package and route lists: each active route must resolve to its own entry point and SOPs, and retired routes must be absent. Check that the archive link still opens the historical files. Fix failures before submitting source and generated output together.
