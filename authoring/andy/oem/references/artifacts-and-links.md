# Artifacts and links

## Visual and design work

- For a brigade process, Pascal prefers the **Numbered sequence diagram** in the Diagram playbook of `html-mode`. Keep one continuous view in English with fixed role columns and numbered steps that Pascal can cite. Follow an explicit request for another format
- Before a non-trivial UI, layout, or copy change, create distinct static mockups and inspect their rendered output
- Follow the delivery rules below for mockups and Impeccable decision pages
- For an Impeccable decision, create a static page with the options and images. Do not start `serve-question`. My reply in the conversation is the decision
- Wait for my selection before you implement

## Delivery

- Inside T3 Code, run `html_preview` then `html_render` by default to show charts, diagrams, comparisons, or quick mockups inline
- Publish an HTML page, visual, diagram or standalone report with `$html-publish` without approval when any of these conditions applies.
  - I ask you to publish (`publier` or `publish`) or ask for a shareable link
  - The artifact needs a durable private URL for notes, a GitHub issue, a bookmark, or updates in place
  - The artifact needs a full-width page or a multi-section report, such as a topology, dashboard, or slide deck
  - You run outside T3 Code, where `html_render` does not exist
- When you create a standalone HTML page to publish, build that page with `$html-mode` first
- When `$html-publish` returns a verified URL, send that URL instead of a local path, `file://`, `127.0.0.1`, or `localhost` URL
- When publication fails, send the absolute path and the retry command
- When I explicitly ask for a local review only, send the absolute path
- For any other page view, never link a local HTML path, `file://`, `127.0.0.1`, or `localhost` URL

## Exports

Use my explicit path first. Otherwise, check `.sdlc-pa.yml` for `exports.root`, then `exports.public_default_root`. If neither exists, follow the project's export instructions.

Without a known destination, save the export under `~/projects/.reports/<repository>/<year>-<month>-<day>-<title>`. Use the repository name across worktrees. Outside a repository, use `_general` for `<repository>`.
