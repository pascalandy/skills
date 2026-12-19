# Publish a release

Pushing a `vX.Y.Z` tag publishes nothing on its own, and this repository uses no GitHub Actions release workflow. Releases are validated and published locally from `main`.

## Prerequisites

- Clean `main` checkout synced with `origin/main`
- `gh` authenticated with release write access on `pascalandy/skills`
- Version number chosen under the 0.x policy in [`CHANGELOG.md`](../../CHANGELOG.md)

## Run the release procedure

Follow [release.yml](../cookbooks/release.yml) (validated against [cookbook.schema.json](../cookbooks/cookbook.schema.json)). Never move or delete a pushed tag, and never edit or replace a published release.

## Related

- [Checks reference](../references/checks.md)
- [Script conventions](../references/script-conventions.md)
