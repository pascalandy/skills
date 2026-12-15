# Decisions that cross procedures

Start with the decision. Read the two terms together in the linked glossaries, then check the quoted phrases in their procedures for conditions and authority. Each pair marks a relationship that matters to the decision. The two columns count equally. Repeated terms count once.

- [Lifecycle, authoring and presentation](01-taxonomy.md) · [Relations](02-ontology.md) · [Actors](03-actors.md)
- [QA](../../authoring/andy/qa-loop/docs/glossary/README.md) · [Data](../../authoring/andy/schema-designer/docs/glossary/README.md) · [Marketing](../marketing/README.md)

Include a sense when two procedures need it to choose an action, scope, actor, proof or stopping condition. Keep a procedure’s private fields and tool syntax at the source. For example, the [working ledger](../../skills/grill-for-unknowns/SKILL.md) tracks planning gaps, the [diagnostic candidate](../../skills/diagnose/references/glossary.md) is a hypothesis and the [headless session ID](../../skills/headless/references/GLOSSARY.md) resumes a CLI conversation. None counts as a finding ledger, closing candidate or worker assignment.

Run `just skill-navigation --check --verbose` to count distinct qualified terms with definitions, required relationships and source passages. Review changes to these decisions against the procedures. The check cannot discover every implicit concept, decide whether a quotation still supports a rule or certify a translation.

## Planning and implementation

| Term | Related term | Decision | Source passages |
| --- | --- | --- | --- |
| `core:Implementation handoff` | `core:Specification` | Pass the agreed context to Poteto only when implementation is requested | [does not automatically activate](../../skills/matt-mode/references/pstack-handoff.md) · [operator's explicit go](../../skills/poteto-mode/SKILL.md) |
| `core:Acceptance criterion` | `core:Implementation handoff` | Carry test expectations into execution | [acceptance criteria](../../skills/matt-mode/references/pstack-handoff.md) · [acceptance criteria](../../skills/brigade-mode/playbooks/nachos/nachos.md) |
| `core:Material unknown` | `core:Acceptance criterion` | Resolve a gap that changes the work before scheduling it | [material gap](../../skills/grill-for-unknowns/SKILL.md) · [unresolved blockers](../../skills/matt-mode/references/pstack-handoff.md) |
| `core:Brief` | `core:Worker` | Give a worker its scope and permitted writes | [Brief each worker](../../skills/poteto-mode/references/agent-runtime.md) · [race the same brief](../../skills/swarm/SKILL.md) |
| `plan:Brief` | `plan:Task` | Use the wave file for task content and the assignment for execution instructions | [full definition of a task](../../skills/rolling-wave-planning/SKILL.md) · [brief no longer agrees](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) |
| `plan:Ready` | `plan:Task` | Recheck dependencies before taking an issue | [An executor can start](../../skills/rolling-wave-planning/references/state-machines.md) · [before claiming](../../skills/rolling-wave-planning/references/qa-task.md) |
| `groom:Ready` | `groom:Story` | Check story detail during refinement | [Definition of Ready](../../skills/grooming-mode/SKILL.md) · [Definition of Ready](../../skills/grooming-mode/playbooks/refine.md) |
| `plan:Epic` | `plan:Wave` | Keep the closing work in its wave | [each epic](../../skills/rolling-wave-planning/SKILL.md) · [displayed wave](../../skills/brigade-mode/playbooks/nachos/nachos.md) |
| `groom:Epic` | `groom:Story` | Group ranked work without adding a wave level | [Story Rank](../../skills/grooming-mode/SKILL.md) · [or Rank](../../skills/grooming-mode/playbooks/refine.md) |
| `plan:Blocker` | `plan:Task` | Check completion of the named prerequisite | [finished blocker](../../skills/rolling-wave-planning/references/state-machines.md) · [blockers, affected paths, prerequisites](../../skills/rolling-wave-planning/references/wave-file.md) |
| `kitchen:Blocker` | `kitchen:Card` | Check why one card must wait before splitting assignments | [Four reasons count](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [list its blockers](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) |
| `plan:Graph batch` | `plan:Wave` | Use the graph for parallelism and the route for assignments | [graph batch is a group of IDs](../../skills/rolling-wave-planning/references/wave-file.md) · [graph batches](../../skills/rolling-wave-planning/SKILL.md) |
| `kitchen:Batch` | `kitchen:Card` | Give each card one implementation owner | [one Cook](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [exactly one successor](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) |
| `core:Call batch` | `core:Worker` | Group related calls for one result | [Group independent calls](../../skills/tool-call-delegation/SKILL.md) · [call batch per distinct result](../../skills/tool-call-delegation/references/worker.md) |
| `core:Task checkpoint` | `core:Worker` | Reconcile worker state before resuming | [task checkpoint](../../skills/poteto-mode/references/agent-runtime.md) · [Reconstruct operational state](../../skills/poteto-mode/playbooks/session-pickup.md) |
| `core:Worktree` | `core:Worker` | Keep concurrent writes separate from review | [disjoint files](../../skills/poteto-mode/references/agent-runtime.md) · [frozen head](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `core:Skill call` | `core:Procedure` | Distinguish requesting a procedure from mentioning data | [procedure or its whole workflow](../../skills/oem/SKILL.md) · [one named procedure](../../skills/matt-mode/SKILL.md) |
| `core:Reference` | `core:Procedure` | Consult data without inheriting another workflow | [A reference alone](../../skills/oem/SKILL.md) · [without changing](../../skills/matt-mode/SKILL.md) |
| `doc:Route` | `core:Procedure` | Choose within the named mode and clarify competing matches | [Two routes fit](../../skills/andy-mode/SKILL.md) · [Two routes fit](../../skills/corey-mode/SKILL.md) |

## Responsibility

| Term | Related term | Decision | Source passages |
| --- | --- | --- | --- |
| `plan:Coordinator` | `plan:Wave` | Route plan changes to the sole maintainer, Head Chef in Nachos | [alone edits](../../skills/rolling-wave-planning/SKILL.md) · [owns the wave plan](../../skills/brigade-mode/playbooks/nachos/nachos.md) |
| `plan:Implementer` | `plan:Task` | Transfer verification only to the assigned successor | [designated successor](../../skills/rolling-wave-planning/SKILL.md) · [closing implementer](../../skills/rolling-wave-planning/references/qa-task.md) |
| `kitchen:Head Chef` | `kitchen:Primary role` | Keep coordination distinct from writing implementation code | [Primary roles](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [Launch](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) |
| `kitchen:Cook` | `kitchen:Batch` | Give a single owner the worktree and stack until transfer | [owns a batch](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [successor batches](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) |
| `kitchen:Epic Check Cook` | `core:Stack` | Verify closure separately from stack delivery | [Epic Check Cook](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [leave the issue open](../../skills/brigade-mode/playbooks/nachos/sop/cook-closing.md) |
| `kitchen:QA` | `kitchen:Supporting role` | The independent QA agent retains the verdict even when a coordinator relays it | [QA owns](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [gives the verdict](../../skills/qa-loop/SKILL.md) |
| `core:Reviewer` | `core:Finding` | Leave resolution of earlier findings explicit | [Silence on an earlier finding](../../skills/review-loop/SKILL.md) · [ledger and open IDs](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `kitchen:Reviewer` | `core:Review verdict` | Keep the reviewer’s judgment separate from the decision to merge | [reviewer returns a valid verdict](../../skills/review-loop/SKILL.md) · [A stop without APPROVE](../../skills/brigade-mode/playbooks/nachos/nachos.md) |

## Review and delivery

| Term | Related term | Decision | Source passages |
| --- | --- | --- | --- |
| `kitchen:Fast track` | `kitchen:Loop 2` | Keep required release work and QA even where a review skip is permitted | [Skip docs and both review loops](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [record permitted skips](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `kitchen:Shipped behavior` | `core:Review approval` | Reassess approval for executable instructions even in Markdown | [Text an agent executes](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [without changing shipped behavior](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `core:Review round` | `core:Review budget` | Count valid verdicts across retries and keep reviewer assignments separate | [valid verdict](../../skills/review-loop/SKILL.md) · [each round](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `core:Review severity` | `core:Finding ledger` | Keep blockers and shoulds open until checked | [until verified](../../skills/review-loop/SKILL.md) · [no open](../../skills/brigade-mode/playbooks/nachos/nachos.md) |
| `kitchen:Loop 1` | `kitchen:Review tier` | Rate the files changed at the current head before selecting a PR review | [Review tier](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [high PR](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `kitchen:Loop 2` | `kitchen:Review seat` | Keep council reviews independent and track rechecks by seat | [Both seats](../../skills/brigade-mode/playbooks/nachos/nachos.md) · [seats to recheck](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `core:Watch` | `core:Merge-ready` | Stopping a watch never grants merge authority | [Missing checks](../../skills/babysit-pr/SKILL.md) · [never authorize merging](../../skills/poteto-mode/playbooks/babysit.md) |
| `groom:Proposal approval` | `groom:Ready` | Check write authorization separately from specification quality | [one final approval](../../skills/grooming-mode/SKILL.md) · [Approval, apply and readback](../../skills/grooming-mode/playbooks/refine.md) |
| `core:Recurring job` | `core:Procedure` | Distinguish repeating jobs from temporary schedules | [recurring agent jobs](../../skills/t3-runtime/references/schedules.md) · [tâche récurrente](../../skills/t3-jobs/SKILL.md) |
| `core:Finding ledger` | `core:Finding` | Reconcile stable IDs and dispositions across review and QA rounds | [stable IDs](../../skills/review-loop/SKILL.md) · [Keep a ledger](../../skills/qa-loop/SKILL.md) · [ledger and open IDs](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `kitchen:Delivery ledger` | `kitchen:Batch` | Count deliveries separately from review outcomes and epic progress | [internal delivery ledger](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) · [Displayed epic count](../../skills/brigade-mode/playbooks/nachos/nachos.md) |
| `core:Decision log` | `core:Log review` | Audit the reasons for a decision against the actual run | [Independent review of the trail](../../skills/show-me-your-work/SKILL.md) · [decisions.tsv](../../skills/poteto-mode/playbooks/autopilot-full.md) |
| `core:Self-review` | `core:Independent verification` | Leave independence unmet when only the author checked | [same agent is self-review](../../skills/poteto-mode/references/agent-runtime.md) · [requested deliverable](../../skills/2nd-pass/SKILL.md) |
| `core:Review approval` | `core:Review verdict` | Check the subject of APPROVE before counting it | [APPROVE on the current subject](../../skills/review-loop/SKILL.md) · [returned APPROVE](../../skills/full-send/SKILL.md) |
| `core:Review waiver` | `core:Review verdict` | Record an allowed exception without fabricating approval | [waiver supplies no verdict](../../skills/full-send/SKILL.md) · [explicit user waiver](../../skills/qa-loop/SKILL.md) |
| `core:Review budget` | `core:Review approval` | Escalate an exhausted loop without crediting approval | [Budget end is not approval](../../skills/review-loop/SKILL.md) · [budget, early stop](../../skills/brigade-mode/playbooks/nachos/sop/cook-run.md) |
| `core:Merge gate` | `core:Merge-ready` | Use the gate for the active workflow | [Merge gate](../../skills/full-send/SKILL.md) · [Merge gates](../../skills/brigade-mode/playbooks/nachos/nachos.md) |
| `core:Frozen head` | `core:Merge gate` | Reassess evidence when a head changes | [head or base change](../../skills/gh-stack/SKILL.md) · [frozen heads](../../skills/brigade-mode/playbooks/nachos/nachos.md) |
| `core:Delivery mode` | `core:Merge-ready` | Separate readiness from authority to merge | [Never merge](../../skills/full-stop/SKILL.md) · [once the merge gate passes](../../skills/full-send/SKILL.md) |
| `gh:Ready for review` | `core:Merge-ready` | An open reviewable PR can still need proof | [regular PR](../../skills/file-pr/SKILL.md) · [ready PR](../../skills/poteto-mode/playbooks/autopilot-full.md) |
| `core:Signoff` | `gh:PR` | Require the project recipe when a status is mandatory | [signoff recipe](../../skills/oem/SKILL.md) · [Green checks, signoff](../../skills/full-send/SKILL.md) |
| `core:Stack` | `gh:PR` | Check base order before landing dependent changes | [lowest unmerged PR](../../skills/gh-stack/SKILL.md) · [contiguous verified run](../../skills/poteto-mode/playbooks/shipping.md) |
| `gh:Review thread` | `gh:PR` | Resolve discussions before ending a watch that requires resolution | [no unresolved threads](../../skills/babysit-pr/SKILL.md) · [then review threads](../../skills/poteto-mode/playbooks/babysit.md) |

## QA and verification

| Term | Related term | Decision | Source passages |
| --- | --- | --- | --- |
| `plan:Final Epic QA` | `plan:Closing candidate` | Test the pinned candidate without claiming the issue | [without waiting for Ready](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) · [issue unclaimed](../../skills/rolling-wave-planning/references/qa-task.md) · [pinned closing candidate](../../skills/qa-loop/SKILL.md) |
| `plan:Intermediate QA` | `plan:Ready` | Wait for integration and task readiness | [intermediate and single-task](../../skills/qa-loop/SKILL.md) · [Merged cards alone do not establish readiness](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) |
| `plan:QA waiver` | `plan:Full check` | Keep Full mandatory when the PM excuses QA | [even with a QA waiver](../../skills/rolling-wave-planning/references/qa-task.md) · [PM waivers](../../skills/brigade-mode/playbooks/nachos/sop/cook-closing.md) |
| `plan:Fast check` | `plan:Full check` | Inspect actual selection before counting a command as full coverage | [partial evidence](../../skills/rolling-wave-planning/references/wave-file.md) · [Verify command](../../skills/brigade-mode/playbooks/nachos/sop/head-chef.md) |
| `plan:Closing candidate` | `plan:Full check` | Require proof for the final combined revision | [fresh QA and Full evidence](../../skills/rolling-wave-planning/references/qa-task.md) · [Full and mandatory checks](../../skills/brigade-mode/playbooks/nachos/sop/cook-closing.md) |
| `qa:Proof` | `qa:Code review` | Keep author observations distinct from a review of the diff | [observed yourself](../../skills/full-send/SKILL.md) · [Code review](../../skills/qa-loop/SKILL.md) |
| `qa:Scenario result` | `qa:Verdict` | Distinguish an unavailable environment from an observed failure | [one result](../../skills/qa-loop/references/qa-agent.md) · [a driver or the launch failed](../../skills/qa-loop/SKILL.md) |
| `qa:Finding` | `qa:Severity` | Report impact on the scenario separately from a review of the diff | [cannot reach the goal](../../skills/qa-loop/references/qa-agent.md) · [severity, scenario](../../skills/qa-loop/SKILL.md) |
| `qa:Check` | `qa:Proof` | Preserve what the command actually ran | [checks and a real run](../../skills/qa-loop/SKILL.md) · [actual value](../../skills/principle-prove-it-works/SKILL.md) |
| `qa:Verdict` | `qa:Round` | Keep independent acceptance separate from author checks | [never gives the verdict](../../skills/qa-loop/SKILL.md) · [passing verdict](../../skills/rolling-wave-planning/references/qa-task.md) |
| `qa:Issue publication` | `qa:Verdict` | Reconcile integration before publishing the saved result | [publish the saved report](../../skills/rolling-wave-planning/references/qa-task.md) · [Publish the saved verdict](../../skills/qa-loop/SKILL.md) |
| `qa:Scenario` | `qa:Surface` | Test on the surface a user operates | [capture the screen](../../skills/qa-loop/SKILL.md) · [matching surface](../../skills/poteto-mode/playbooks/feature.md) |
| `qa:Evidence` | `qa:Run folder` | Keep the artifacts after cleanup | [run folder](../../skills/qa-loop/SKILL.md) · [proof artifacts survive](../../skills/create-verification-skill/SKILL.md) |
| `qa:QA machine` | `qa:GUI session` | Confirm the desktop before visible tests | [GUI agent](../../skills/rolling-wave-planning/references/qa-task.md) · [QA machine](../../skills/qa-loop/SKILL.md) |
| `qa:Promotion` | `qa:Regression graph` | Preserve acceptance only for the permitted scenario move | [commit of the promotion](../../skills/qa-loop/SKILL.md) · [only promotes](../../skills/full-send/SKILL.md) |
| `qa:UAT` | `qa:Round` | Leave user acceptance to the PM | [Does the UAT](../../skills/rolling-wave-planning/SKILL.md) · [does the UAT](../../skills/qa-loop/SKILL.md) |
| `qa:Demo` | `qa:Evidence` | Show the result of verified behavior | [show the demo](../../skills/qa-loop/SKILL.md) · [demo of each wave](../../skills/rolling-wave-planning/SKILL.md) |
| `core:Regression test` | `core:Acceptance criterion` | Prove the original failure before changing production code where practical | [fails for the intended reason](../../skills/tdd/SKILL.md) · [failing-test-first](../../skills/poteto-mode/playbooks/bug-fix.md) |
| `core:Feature map` | `core:Verification skill` | Check whether a real user journey is already covered | [feature map](../../skills/create-verification-skill/SKILL.md) · [feature map](../../skills/maintain-verification-skill/SKILL.md) |
| `core:Verification run` | `core:Verification skill` | Compare observations against the right run | [verification run](../../skills/diagnose/references/parity.md) · [parity](../../skills/poteto-mode/playbooks/bug-fix.md) |
| `data:Schema validation` | `data:Schema` | Distinguish checking shape from testing behavior | [Validate each supported schema](../../skills/schema-designer/SKILL.md) · [cannot verify agent behavior](../../skills/writing-for-agents/SKILL.md) |
| `data:Contract` | `data:Data model` | Preserve the reader and writer agreement during a change | [contract, a tool](../../skills/schema-designer/SKILL.md) · [its own CLI contract](../../skills/coding-standard/SKILL.md) |
| `data:Defect` | `data:Preference` | Separate a broken agreement from a stylistic choice | [separately from defects](../../skills/schema-designer/SKILL.md) · [Skip style](../../skills/review-loop/SKILL.md) |
| `data:Migration` | `data:Schema version` | Check compatibility before rewriting existing records | [schema version](../../skills/schema-designer/SKILL.md) · [migrations preserve the required facts](../../skills/schema-designer/references/checklist.md) |

## Knowledge and presentation

| Term | Related term | Decision | Source passages |
| --- | --- | --- | --- |
| `doc:Glossary` | `doc:Architecture decision record` | Separate a term from the rationale for a design choice | [glossary and nothing else](../../skills/matt-mode/playbooks/domain-modeling/domain-modeling.md) · [glossary or ADR](../../skills/grilling/SKILL.md) |
| `doc:Ontology map` | `doc:Corpus` | Map relationships across the supplied texts | [concepts.md](../../skills/andy-mode/playbooks/ontology.md) · [ontology](../../skills/andy-mode/SKILL.md) |
| `doc:Source` | `doc:Corpus` | Verify what a source supports before relying on the extracted claim | [trace which facts support](../../skills/search-online/SKILL.md) · [against what you observed](../../skills/principle-prove-it-works/SKILL.md) |
| `view:Mockup` | `view:HTML artifact` | Choose a static review for hierarchy | [mostly static](../../skills/html-mode/playbooks/prototype.md) · [mockup that faithfully reproduces](../../skills/html-mode/SKILL.md) |
| `view:Prototype` | `view:HTML artifact` | Try a bounded flow or discard an experiment after the decision | [bounded flow](../../skills/html-mode/playbooks/prototype.md) · [throwaway instrument](../../skills/poteto-mode/playbooks/prototype.md) |
| `view:Publication receipt` | `view:HTML artifact` | Check publication identity separately from local rendering | [durable receipt](../../skills/html-publish/SKILL.md) · [receipt persistence](../../skills/html-mode/SKILL.md) |
| `view:State invariant` | `view:Prototype` | Require a model check for a claim about every reachable state | [as an INVARIANT](../../skills/statechart/SKILL.md) · [each invariant](../../skills/rolling-wave-planning/references/state-machines.md) |

## Marketing

| Term | Related term | Decision | Source passages |
| --- | --- | --- | --- |
| `market:Product marketing context` | `market:Ideal customer profile` | Reuse existing positioning before collecting audience information | [positioning and messaging](../../skills/corey-mode/playbooks/product-marketing/product-marketing.md) · [product-marketing.md](../../skills/corey-mode/playbooks/customer-research/customer-research.md) |
| `market:Offer` | `market:Ideal customer profile` | Check what is sold and to whom before changing copy | [thing, not the page](../../skills/corey-mode/playbooks/offers/offers.md) · [offer compelling](../../skills/corey-mode/playbooks/ads/ads.md) |
| `market:Lead` | `market:Ideal customer profile` | Qualify prospects before a sales handoff | [lead lifecycle](../../skills/corey-mode/playbooks/revops/revops.md) · [Define the ICP](../../skills/corey-mode/playbooks/prospecting/prospecting.md) |
| `market:Signup` | `market:Activation` | Locate friction before or after account creation | [signup and registration](../../skills/corey-mode/playbooks/signup/signup.md) · [Defining Activation](../../skills/corey-mode/playbooks/onboarding/onboarding.md) |
| `market:Conversion` | `market:Primary metric` | Name the target action before selecting the measure | [Primary Conversion Goal](../../skills/corey-mode/playbooks/cro/cro.md) · [Primary metric](../../skills/corey-mode/playbooks/ab-testing/ab-testing.md) · [key conversions](../../skills/corey-mode/playbooks/analytics/analytics.md) |
