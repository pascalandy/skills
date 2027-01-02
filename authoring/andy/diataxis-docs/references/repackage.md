# Repackage a project

## Conflicting layouts

Read the declared layout and the actual tree separately. Retired directories include `plan/` at the repository root and `ideas/`, `archive/` or `explanation/` at any depth under `docs/`. Treat their contents as source material only.

- **Audit** — Report both the mismatch and the proposed destinations. Leave everything in place
- **Update** — Complete the requested change in its existing, non-retired home. For a new page, use its canonical path if local instructions allow it. Create only its necessary parents and links. If a declaration forbids that path or the target is retired, return the proposed text and path in the reply. Request a narrow exception or a migration of the declaration. Continue any independent edits
- **Rewrite** — A request to migrate the declared layout or explicit PM permission must cover the declaration itself. General autonomy to rewrite prose does not change repository policy. If permission is missing, propose the mapping and leave the conflicting paths alone

For example, a flag correction belongs in the existing CLI reference even if the project declares an old layout. For “add why we chose SQLite”, confirm the settled choice. If `AGENTS.md` mandates the retired location, propose `docs/north-star/decisions/D001-use-sqlite.md` and its index entry in the reply, assuming D001 is free. Write neither file until the conflict is resolved.

## Map existing content

1. Run the read-only check. Inventory pages, fragments, plans, scattered notes, procedures, callers and declarations in scope. Resolve factual drift before merging duplicates
2. For each item, record its source, primary evidence, action, [destination](structure.md#route-by-reader-question) and callers. Choose keep, update, split, merge, move, redirect or remove. Preserve unique examples and terms. Age alone proves nothing
3. Identify permanent requirements, settled choices, initiative outcomes, open work and ideas in each old plan. Map finished work to its lasting facts. Map only remaining work to Brigade, including the remainder of an active old plan. Make every proposed drop explicit
4. Present the mapping. In a rewrite, wait for permission to move or delete existing material unless the mandate already covers it. Obtain the PM's agreement to the plan mapping before retiring any plan source

In audits, report the proposed mapping after the applicable read-only checks. Do not seek permission to execute it.

## Apply an authorized mapping

1. Preview setup for the intended subjects and language. Reconcile existing paths and scaffold only what is missing
2. Repackage the verified facts. Replace vague claims with observable examples. Keep one canonical version and link from other pages. Route files in catch-all folders individually
3. Hand plan conversion to Brigade under its readiness rules. Have it upgrade its own files and map other plans by meaning. If conversion is blocked, preserve the originals and report each pending item
4. Update declarations, indexes, validators and inbound links together within scope. Keep redirects only in permitted locations. If a caller cannot move, report the blocker before removing its target
5. Confirm that each unique fact, incident lesson and open item has a verified destination or an agreed drop. Only then remove redundant narratives and obsolete material within permission. Git retains history. Do not create an archive
6. Repeat the structure, link, reachability and content checks. Compare the result with the inventory. Report any retained source, its reason and what still needs approval
