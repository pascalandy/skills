---
name: "council"
id: "329873"
description: "Use only when explicitly invoked as `council` or `concile`."
kind: "dev"
configuration-is-needed: true
---

# Council

Run independent read-only delegates in parallel on a code change, plan or
document, and ask each for a score out of 10.

- **Advice (default, 1 round).** Get 2 parallel opinions (or 3 when asked for
  three agents). Summarize findings, disagreements and next steps, then stop
  without editing the reviewed subject.
- **Consensus (explicit).** Only when the user asks for agreement ("vrai
  council", "que les agents s'entendent"). Run 3 delegates in parallel until
  every seat reaches `>= 8.6/10` and `APPROVE` with no open `blocker` or
  `should`, up to 4 rounds.

A model, effort or seat count the user names wins; in consensus mode, a
user-named score target or round cap wins too.

## Reviewer families

**Reviewers come from other model families than the author.** The author is the
model that wrote the subject, whichever agent runs the council. Fleet owns the
families, the available models and their order.

- Two seats: pass the author to Fleet, which drops that family. Repeat
  `--author` for several authors. If the author is unknown, omit it. If no
  candidate remains, ask
- Three seats, in advice or consensus, keep one seat per family. Omit
  `--author` and mark the author's family seat in the report
- When Fleet returns fewer seats than expected, run those and report the
  missing seat. Consensus needs at least two seats, and every seat that runs
  must agree
- A model the user names still wins. If it shares the author's family, say so in
  the report

## Running rounds (consensus)

- Count each parallel review pass as one round. Verify each finding empirically
  before editing; freeze the subject while a round runs, and apply only the
  smallest in-scope fixes between rounds.
- After substantive edits, rerun all selected seats on the delta and open
  findings; after a rebuttal or clarification alone, rerun only seats that have
  not yet met agreement.
- Fight scope creep: never add tests or helpers just to chase nits or higher
  scores. Stop as blocked if `max_rounds` runs out or a finding stays disputed
  after two replies, and show both sides for the user to decide.

## Reporting

Report the results in the thread. If a PR is open, edit the PR description (do
not post a comment) to place this table before the final attribution line:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Delegate 1 | 7/10 | 9/10 |
| Delegate 2 | 7/10 | 9/10 |
| Delegate 3 | 8/10 | 10/10 |
```

Use the report name from each delegate's loader card.
Write `no score` if a delegate omits a score. Never invent a score.

## Specifications

- **Fleet profiles.** Fetch seats with
  `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile council --author <author>`
  (2-seat advice),
  `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile council-3`
  (3-seat advice), or
  `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile council-consensus`
  (consensus). `<author>` is a model ID, a Fleet alias or a family such as
  `claude` or `gpt`. Without fleet, stop and report it.
- **Loader cards.** For each seat's driver, read only the card of `ag-loop`
  (`antigravity`), `cc-loop` (`claudeAgent`), `codex-loop` (`codex`) or
  `dsf-loop` (`pi`) for its enabled T3 provider rule, effort option, route
  outside T3 and report name. Use the profile's effort, not the card's loop
  effort. Do not run `review-loop`.
- **T3 launch.** Call `orchestrator_capabilities` with `search` set to each
  model name, match each driver to an enabled `providerInstanceId` supporting
  the model and effort, and launch seats in parallel with `delegate_task`
  (`role: "review"`, `mode: "async"`, a fresh `clientRequestId` per seat and
  round; never `t3_thread_send`, `create_threads` or `t3_thread_launch`).
  Cancel a failed seat and verify it stopped before replacing it. Report an
  unavailable seat instead of substituting.
- **Saved brief.** When the caller requests a saved brief or this conversation
  has one for the subject, follow `review-brief` only for **Use a saved brief**.
- **Consensus rules.** Ask for a score out of 10, `VERDICT: APPROVE` or
  `CHANGES`, and findings (`blocker`, `should`, `nit` as `review-loop` defines
  them); keep a finding ledger with stable IDs. `no score` never satisfies
  agreement, `CHANGES` with nits alone stops without claiming agreement, and
  budget exhaustion or a dispute is never agreement. Once agreement is reached,
  make no edits for `nit`s alone.
