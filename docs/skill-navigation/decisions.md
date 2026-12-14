# Choose a procedure when terms overlap

Start with the decision you need. The [skill index](README.md) helps you find the procedure. The [SDLC ontology](../ontology/README.md) explains the shared vocabulary. Follow the procedure for the actual rules and permissions.

## Ready for what?

| Question | Where to check |
| --- | --- |
| Can I begin this task in a wave? | [Task readiness](../../skills/rolling-wave-planning/references/state-machines.md#ready) |
| Does a story have enough detail? | [Definition of Ready](../../skills/grooming-mode/SKILL.md#definition-of-ready) |
| Which label can I apply to that issue? | [Label rules](../../skills/label-for-issues/SKILL.md#classification-rules) |
| Can the PR watcher stop waiting? | [Watch modes](../../skills/babysit-pr/SKILL.md#everywhere-else-pr-wait) |
| Can reviewers start? | [Ready for review](../ontology/01-taxonomy.md#records) |
| May the change merge? | [Delivery modes](../ontology/01-taxonomy.md#delivery), then the applicable [Full Send gate](../../skills/full-send/SKILL.md#merge-gate) or [Nachos gates](../../skills/brigade-mode/playbooks/nachos/nachos.md#merge-gates) |

## Which QA phase?

An approval covers a review of a change. A QA verdict covers a running build. When both are required, check [the agreement between code review and QA](../../skills/qa-loop/SKILL.md#contract-with-code-review).

In Nachos, identify the phase before reserving a machine or claiming an issue. [Final Epic QA](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md#final-epic-qa) distinguishes testing the candidate from publishing the result. [QA items](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md#qa-items) covers readiness for intermediate tests.

## Who receives the brief?

The [task brief](../ontology/01-taxonomy.md#wave-plan-plan) describes the work. The [worker brief](../ontology/01-taxonomy.md#delegation) gives a session its assignment. Follow [Matt's handoff](../../skills/matt-mode/references/pstack-handoff.md) when a planning request leads to a separate implementation request.

## What are you coordinating?

Choose [SDLC orchestration](README.md#sdlc-orchestration) to plan, build, review or deliver software, even when working alone. Choose [Agents and environment](README.md#agents-and-environment) to start a worker, select an environment or run parallel tasks, including research outside software development.

## What should the reader receive?

Ask what the user wants to produce and which source to use. Use [the glossary route](../../skills/andy-mode/playbooks/glossary.md) for a controlled vocabulary or [the ontology route](../../skills/andy-mode/playbooks/ontology.md) to map a corpus of texts.
