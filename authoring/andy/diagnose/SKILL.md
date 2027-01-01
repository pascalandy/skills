---
name: "diagnose"
id: "951092"
description: "Use for any request to debug, find a root cause, or explain why something fails or got slower, before reading code. Also use when a project’s verification run fails, or to check a claimed cause, repro, or fix."
kind: "dev"
---

# Diagnose

Prove the cause of a failure empirically, from facts, then hand the reading that exposed it to the lane that fixes it.

A **fact** is an observation a tool or a report made, saved with its source. A **hypothesis** is anything you derive from facts, including a repro and someone's claimed cause. Facts constrain hypotheses, and a **control** turns facts into **signals**: readings that differ between the failing case and a case that differs from it in the suspected factor only. Code tells you what can happen, not what did, so read code only to explain a named signal.

The method restates Cindy Sridharan's post [How to effectively debug when you no longer understand the code](https://copyconstruct.medium.com/how-to-effectively-debug-when-you-no-longer-understand-the-code-bd3dcb2c5f7b) in our own words, sharpened by a survey of prior work.

## References

- [glossary.md](references/glossary.md): every term this skill uses, one meaning each. Read when a term is unclear
- [case-file.md](references/case-file.md): the case file template, its column rules, and how to read the matrix by hand. Read at step 0 and before writing any row
- [ladders.md](references/ladders.md): the layers of each stack, from the cheapest to the deepest, with probes and cautions. Read at step 1 and before each descent
- [parity.md](references/parity.md): when two readings agree, the noise floor, normalization, and the launcher environment a repro and a proof run in. Read before comparing a variable with a control, a repro with the field, or a fix with the control
- [principles.md](references/principles.md): the 28 rules the steps come from. Read when a step does not fit the case

## Rules for every path

- **The write rule.** Facts are append-only. Append a fact only for a saved artifact or a quoted report, with its source. Never edit or delete a fact row: when a fact looks wrong, log a `reverify` row, gather it again, and append the new fact with `supersedes`. State no reading you did not gather
- **Absences need coverage.** "No logs" counts against a hypothesis only when the logs would have recorded it. Write what the probe could see next to the absence
- **One contradicting fact eliminates.** Lack of support does not. Every elimination cites the fact
- **The requested outcome bounds the work.** For a `diagnosis` request, change no file in the product under diagnosis: list repairs as follow-ups
- **State the claim level** in every reply: `consistent`, `confirmed`, `fixed`, `external`, or `open`, as the glossary defines them. Only the field re-read of step 9 earns `fixed`
- **Review eliminates.** At each checkpoint, call the `interrogate` skill with one reviewer from another model family and the case file as its fact packet. Its verdict is "eliminated by F#" or "survives F1 to Fn, missing ...", never a confirmation. Append what the reviewer proposes as rows with `by: reviewer`. Report the review in its verdict words, even when your own claim level is `confirmed`: never write that a reviewer confirmed, accepted, approved, or verified a cause. When no reviewer can be launched, log the review as skipped with the reason; never record a review nobody ran

## Pick the path

Record the requested outcome, `diagnosis` or `fix`, then pick:

- **Quick path** when the report's own facts leave one plausible cause, one cheap probe can test that cause's killing prediction, and the bug is not in production. Follow [Quick path](#quick-path)
- **Case file** otherwise, and from the quick path at the first retraction or the moment two hypotheses survive. Follow [Steps](#steps)
- **Resume** when a case file exists for this failure: read it and its artifacts, check each fact against its artifact, and continue at the step its Log reached

## Steps

Copy this checklist and track your progress:

```
Diagnosis progress:
- [ ] Step 0: Open the case
- [ ] Step 1: Gather layer 1
- [ ] Step 2: Choose the control and pair
- [ ] Step 3: Hypothesize from signals
- [ ] Step 4: Judge and steer
- [ ] Step 5: Validate
- [ ] Step 6: When stuck (repair, then descend)
- [ ] Step 7: Decide
- [ ] Step 8: Hand the fix to the lane (fix requests only)
- [ ] Step 9: Close with the field re-read
```

**Step 0: Open the case.** Keep the case out of Git. Do not open source files yet.

- Run `echo "${XDG_STATE_HOME:-$HOME/.local/state}/diagnose-cases"`. Use the path it prints, even if another path looks more familiar
- In that folder, create `<repo>/<YYYY-MM-DD>-<slug>/case.md` from [case-file.md](references/case-file.md). Use the repository name for `<repo>`
- Store raw artifacts in `artifacts/` beside `case.md`
- Record the affected hosts, users, versions and time window as the variable
- If `AGENTS.md` names a verification skill (`verify-<app>`), read its driver instructions. Otherwise, record `none named`. Check the external run records for the affected readings and the last good run
- Read past cases under `diagnose-cases/<repo>/`

Done when the case header is complete.

**Step 1: Gather layer 1.** Append every fact the report carries. Run the cheap exclusions first: the deployed build is the one you think, flags and config match between variable and control, the time windows line up, no resource is exhausted, no upstream dependency changed. Then read raw telemetry, config, flags, and the list of changes between the last good and first bad version, such as `git log --stat`; their code waits for step 3. Fan out across sources and across failing instances. Read Pascal's machines through the `fleet` skill with read-only probes where `fleet/references/ACCESS.md` permits them; authorized probes need no extra approval, while restricted hosts such as `mbp` keep their `ACCESS.md` limits. When the report gives repro steps, record the failing launcher's environment as [parity.md](references/parity.md) says and run them in it now: the repro becomes a hypothesis, and its readings are `lab` facts. Done when every source the report names is read or recorded as unavailable.

**Step 2: Choose the control and pair.** Prefer a standing control, such as the verification skill's last good run. Otherwise take the case that differs by the suspected factor only: the flag off, the last good version, an unaffected cohort. A louder failure that fails differently, already in the data, is often the cheapest good control. When both a last good version and an unaffected input exist, read the variable against each: one separates a change in the code, the other a change in the input. Fill the three control columns, including why the control is not broken the same way. Read the same quantities on the control, as counts rather than presence, on every control instance you named, and count differences in both directions: a reply the control gets and the variable never gets is a signal. Read a second control when readings vary, to measure the noise floor. When failing instances disagree, cluster them and run one matrix per cluster. Then call `interrogate` on the control. Done when every fact has a kind and at least one signal exists, or the next step is a descent.

**Step 3: Hypothesize from signals.** Each hypothesis cites the facts it starts from and the prediction that would kill it. Now read code, scoped to a signal: "which paths at the deployed version could produce F6", not "how does the client work". Keep three to seven live hypotheses, plus the `H0` reservation. Put the tempting suspects on the slate so a fact eliminates each one: every change in the diff between last good and first bad, the cause a past postmortem or the report itself names, and one cause outside the component you suspect. Done when every signal and symptom is explained by a hypothesis or marked unexplained.

**Step 4: Judge and steer.** Mark every live hypothesis against every in-scope signal and symptom, with a reason. Count each signal's strength by hand, as [case-file.md](references/case-file.md) shows. A strong signal, explained by one or two hypotheses: discriminate between them. All signals weak: descend. Before each discrimination probe, write in the Log what each live hypothesis predicts, and skip the probe when the predictions all agree. Then call `interrogate` on the matrix. Done when the case file's next step is `validate`, `discriminate`, `tactics`, or `descend`.

**Step 5: Validate.** Empirically verify the candidate's killing prediction. Where it is safe, toggle the suspected cause and watch the strong signal move. Judge the candidate against every in-scope fact, noise and context included. Check repro parity as [parity.md](references/parity.md) says. For a combination, remove each member in turn and name the fact it leaves unexplained. Gather the one to three facts the conclusion rests on again, by an independent path. Then call `interrogate` on the validation. Done when the candidate survives every in-scope fact and the review, and its claim level is written.

**Step 6: When stuck.** When no candidate survives, repair the hypotheses in this order, logging each tactic: reverify the facts, split a coarse hypothesis, merge per-instance ones, combine complementary ones, and only then draw a new one from existing facts. When every signal is weak or the tactics fail, descend one layer down the ladder and pair the new readings with the same control. Process captures run through poteto-mode's `runtime-forensics` or `trace-forensics` playbooks, or the `diagnose-crash` skill for a core dump, each returning facts. After a retraction, hypothesize again in a fresh context, such as a subagent given only `case.md`. After three failed fixes, attack the premise. Stop with claim level `open`, naming the missing observation, when the deepest reachable layer is read, no valid control can be had, access is refused, the case's budget is spent, or two descents in a row bring no new signal. Done when a candidate exists or the case is `open`.

**Step 7: Decide.** List the fix options with their tradeoffs and a recommended default. When the repair stays inside the agreed work, take the recommended option and say why. Otherwise ask Pascal one question. Rollback, escalation, and dropping support stay Pascal's calls. When the cause sits in a component Pascal does not own, draft the owner's bug report, every claim citing a fact and its artifact, and send nothing. A `diagnosis` request stops here, with the decision as a recommendation. Done when a Decisions row exists.

**Step 8: Hand the fix to the lane.** For a `fix` request only. Add an automated regression test that fails on the unfixed code. Put each repeatable user expectation in its `docs/qa/` procedure. Use `maintain-verification-skill` only if the app driver needs a change.

Capture the reading that exposed the bug on the unfixed code. Make the fix and run the project's checks. Repeat the measurement on the same test surface and check each control again. Save the readings and their normal values in the [run record](references/parity.md#verification-run) outside the repository. Sweep the code for other instances of the same pattern. Done when the pre-merge proof is in the case file.

**Step 9: Close with the field re-read.** After the merge and the deploy, read the reading that exposed the bug where the bug was seen. If a verification run caught the failure, take that reading from a verification run on the same machine. Claim `fixed` only when that reading matches the control, the reported symptom is gone, and a residual check finds no other failing instance. Before the merge, say what this re-read must show and leave the claim below `fixed`. Then hand the case to the retros with its Interventions. Done when the Close section holds the re-read or the reason the case stays open.

## Quick path

It keeps the method and drops the bookkeeping: no case file and no slate of hypotheses. Before any code change, read the reported reading on the failing version and on a control. In the reply, keep the control, the probe and its result, the fix's parity reading for a fix request, and the claim level. When a quick-path fix enters the lane, write its evidence into a case file for the handoff and the field re-read, without a second intake.

## Reply

Lead with the cause and its claim level. Include these details in the reply itself.

- The control and why it is fair
- The signal, both readings and their sources
- Each eliminated hypothesis and the fact that ruled it out
- The reading that exposed the bug and its normal value for every future verification run
- The fix options, their tradeoffs and the option you chose or recommend
- What the field re-read must show
- The case file path if you created or resumed a case

For an `open` case, name the observation that would change the claim level. A link to the case file cannot replace these details.

Every reading in the reply names where it came from: the probe or command, each host, bundle, or file it was read on, and the line when there is one. A reading stated for several hosts or bundles was read on each of them; otherwise name the ones it was read on. Take a line number from a read of that one file, such as `grep -n` or `nl <file>`, never from a listing of several files. A number you computed, from readings, code, or config, such as a projection or a share, is labeled as derived and shows its inputs. A number nobody measured stays out, and so does a count you did not see printed, such as a test total that `tail` or a quiet flag cut off.
