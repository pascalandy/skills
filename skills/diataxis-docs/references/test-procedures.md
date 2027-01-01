# Write test procedures

Apply these writing practices from `cookbook` even if that skill is unavailable. Authoring a procedure authorizes simulations with fictitious data only. A real run needs a separate mandate.

## Choose the file

When a change adds or alters a repeatable user goal, its author adds or updates the procedure in that change. Use one `docs/qa/<user-goal>.yml` per goal. Keep automated tests beside the code.

Aim for three to eight tests. If a goal needs more than twelve, split it into smaller goals. Above twelve files, group the files by product area, one folder deep. Get permission before moving existing files.

In `docs/qa/INDEX.md`, list machines, shared preparation and a link per goal. Link the project's `verify-<app>` skill for launch and driver instructions if available. Otherwise point to the project's setup guide. Keep the user actions and observable checks in the procedure.

## Write from observed behaviour

1. Compare the starting state with the intended outcome. Verify the environment, prerequisites and exceptions. Resolve unclear scope with the requester before drafting
2. Use the [procedure schema](qa.schema.json). If the QA directory is missing, create its index, schema copy and requested file. Link the index from the project entry point. Review any schema differences before updating the project copy
3. Give each test a project-wide, stable kebab-case ID. Use concrete data and one action per step. In `expected`, list one or more observations. Give each visible result its own item
4. Put common setup in `prepare` and restoration in `cleanup`. Use `after` for mandatory predecessors in the same file. Describe conditional steps and failure recovery in words. Give each independently authorized action its own test
5. When a permanent requirement applies, link its exact business-case ID in `requirement`. Omit the field if none applies. Never invent a requirement to fill it
6. For a sensitive effect, state who must permit what in `approval`. Put the risk and safe alternative before the action. A procedure cannot grant permission

For example, this local fixture has two products. In this example only, the business case identifies the search requirement as `R-01`.

```yaml
goal: Find a product by name
environment: Local demo store with Tea and Coffee
tests:
  - id: search-match
    requirement: R-01
    steps:
      - Enter Tea in the search box.
    expected:
      - The list shows one result, Tea.
      - The browser address ends with /search?q=Tea.
  - id: search-clear
    after: [search-match]
    steps:
      - Clear the search box.
    expected:
      - Both Tea and Coffee appear.
  - id: search-no-match
    steps:
      - Replace the search text with Mint.
    expected:
      - The empty state appears.
      - The list contains no product rows.
cleanup:
  - Clear the search box if it still contains text.
```

## Check the procedure

Run the project parser and the documentation check. The checker validates the YAML against the supplied schema even if the local copy differs. It checks IDs, dependencies, cycles and requirement links. Inspect the text for misplaced requirements, results and evidence. A schema cannot distinguish a result disguised as an expectation.

For each simulation, start from observed state. List the proposed actions and effects by number. For a real run, wait for full or partial permission. Map authorized numbers to stable IDs, including setup and cleanup effects. Preserve that scope on resumption.

- **Partial permission** — Run only authorized actions. If a predecessor failed or still needs permission, mark the dependent test blocked outside the procedure
- **Interruption** — Recover the approved IDs and inspect uncertain effects before retrying. Stop if you cannot establish the state or permission
- **Already done** — Verify the outcome and skip the duplicate action. Record the observation separately for that ID

Report the expected and observed outcomes of each simulation. Keep run records and evidence in the project's external QA location.
