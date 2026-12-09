---
name: "tool-call-delegation"
description: "Use when asked to delegate every tool call."
kind: "dev"
configuration-is-needed: true
---

## Tool call delegation

The lead agent schedules every tool call except public web research, delegates their execution, verifies the evidence, and writes the answer. Edit files yourself with the harness's file tools. Change your own worktree yourself too, such as by committing or switching branches. Run [direct commands](#direct-commands) first, without the steps below. Use direct calls for delegation setup and communication. Route public web research, external searches, and web page fetches to `$search-online`.

1. Confirm `uv` with `uv --version` ([install uv](https://docs.astral.sh/uv/getting-started/installation/)). Pick a profile for each batch: `tool-call-delegation` when every operation names its exact tool and arguments, or a mechanical rule that derives them; `tool-call-delegation-judgment` when the worker must choose, filter, or summarize, or when you are unsure. Read the profile's ordered candidates with `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile <profile>`. If the command fails, report its error before launching an agent.
2. Use the caller's explicit model or effort in place of the default. Restrict eligibility to any driver or provider the caller names. Report an unavailable explicit choice unless the caller authorized a fallback.
3. Use the harness's delegation tools. In T3, load `t3-runtime` and use `orchestrator_capabilities` to match the driver, exact model and effort to an enabled provider that can run child tasks. Search for a model by its exact ID before ruling it out when the short catalog omits it. Map the effort to the option advertised for that model.
4. Divide ready work into bounded batches with distinct results. For example, once the required project instructions are read and the revision is known, source inspection, evidence gathering for a plan audit, and an isolated test run can each go to a fresh worker. One command outside the direct commands needs only one worker. Order calls that require an earlier result or could conflict on shared state.
5. Set a concurrency limit within both caller and harness limits. Launch a fresh worker asynchronously for each ready batch that fits before waiting on any worker. Reserve a slot from launch until the batch and its stateful follow-ups finish and the harness releases the worker. Dispatch the next ready batch as soon as capacity permits. One exception applies to a batch that only reads and is the last one before you end your turn. In any harness, launch and verify that batch as step 7 says for T3, with the harness's bounded wait. In T3, set `mode: "wait"` and `timeoutMs: 45000` on `delegate_task`. A fast result then returns in the same turn. If the wait times out, the result arrives later, as usual.
6. For each batch, try eligible candidates in profile order. Give each launch attempt a unique ID in its startup message, send the startup rules, and ask the child to acknowledge that ID. Record the returned child handle against it. Advance if a candidate is unavailable or if the harness confirms that no child started and no work ran. For an uncertain launch, recover only a child that uniquely matches that attempt. If it remains uncertain, keep its slot reserved, report the blocked batch and its dependents, and continue independent work within the limit.
7. In T3, put the exact step 8 operations in the launch message, after the startup rules. Name your thread ID as the requester. Before you use the result, verify the provider instance, driver, exact model, and effort against the selected candidate. Read the driver from capabilities and the other settings from the returned metadata. In other harnesses, verify these settings in harness metadata before you send operations to the started or recovered child. If a setting differs or cannot be verified, or the worker refuses the batch, cancel the worker if still active, discard its result, and advance to the next candidate. If no candidate starts, passes this check, and accepts the batch, report why each candidate failed. Then run the batch's calls yourself, except when step 2 reports an explicit choice or step 6 keeps the batch blocked. Retry an operation only as step 8 allows.
8. Give each worker only its batch context. Give each operation an ID, the exact tool, its arguments or the rule for deriving them, and the evidence you need to verify the result. For a shell command, give its absolute working directory. Also say whether it runs in the worker's local shell or through a named remote hop, such as `ssh <host>`.
   - If one call suffices, send it as is. Group calls only when doing so saves a round trip or reduces the output you need to read: use the smallest authorized script that preserves dependencies, or mark independent calls for parallel execution.
   - Keep a follow-up with its worker when it needs worker-local state, such as a running command. Once the batch is done, let the worker finish or close it if the harness requires an explicit release.
   - Let the agent chain calls when you can specify how a result determines the next arguments. When the next operation needs your judgment, inspect the evidence before sending it.
   - Bound output at the tool call. Specify the fields, excerpts, or artifact locations to return. When full output is required, retain it in an authorized artifact or return it in identified chunks. Split a large audit by file or section before dispatch so one worker need not read the whole corpus.
   - If evidence is cut off, request only the missing part by ID, cursor, or range. Keep confirmed results. If an operation's outcome is unclear, verify its state before retrying. Retry only work that is still needed and safe to repeat. Report any required evidence you cannot recover.

Give the agent these rules at startup:
- Execute calls as specified. Run calls marked parallel concurrently
- Follow each running command to completion. When a command may outlast your shell tool's timeout, write its output and exit code to a file. Then read the file. Each file that keeps output holds stderr with stdout, as in `<command> >file 2>&1; echo "exit=$?" >>file`
- Return each command's ID, exit code (or status when it has none), requested output, and errors, copied verbatim, never retyped. Flag missing or truncated output
- Use a fallback only when its stated trigger occurs and its exact action was supplied
- Make the choices your batch assigns, such as selecting, filtering, or summarizing. For any other decision, ask the lead agent and continue independent calls while waiting
- Report only to the lead agent, in your final reply. Send no message to any other thread or agent

## Direct commands

When a command matches one of these forms exactly, run it yourself:
- `git --no-optional-locks status --porcelain` or `git worktree list`
- `git diff [--no-renames] --stat|--numstat|--name-only [<rev> [<rev>]] [-- <path>...]`, `git range-diff <rev>..<rev> <rev>..<rev>`, or `git log --oneline -n <N> [<rev>]`, with N up to 20
- `gh pr view <n> --json <fields> [-R <repo>]` or `gh pr checks <n> --json <fields> [-R <repo>]`
- `gh pr list --json <fields> --limit <N> [-R <repo>]`, with N up to 20
- `rg -c`, `rg -l`, or `rg --max-count <N>` with N up to 20, then `<pattern> [<path>]`
- `ls <dir>`, `cat <file>`, or `sed -n '<start>,<end>p' <file>`
- `just [-f <path>/justfile] ctx <subcommand> [<args>]`, when that `justfile` defines `ctx`. Add `-f` outside the project. Run it before the other forms: it replaces a chain of them

When another local command prints under 1,000 characters, run it yourself too, even when it writes a file. Delegate every other command. Changes to your own worktree stay with you, outside the wrapper below.

Run each direct command in this wrapper:

```bash
out=$(timeout 20 <command> 2>&1); rc=$?; printf '%s\n' "${out:0:8000}"; echo "exit=$rc chars=${#out}"
```

If `exit` is 124 or `chars` is over 8,000, delegate the command. Before you rerun a command that writes, check its state as step 8 says. When a command outside the forms prints over 1,000 characters, delegate its later runs. To make independent direct commands cost one call, send them in one message.
