# Run a worker

Handle setup and worker communication yourself.

## Prepare the batch

1. Give each batch a distinct result. For a large audit, split the work by file or section
2. Pick a profile for each batch
   - For exact tools and arguments or a mechanical rule that derives them, use `tool-call-delegation`
   - If the worker must choose, filter, or summarize, use `tool-call-delegation-judgment`. Use this profile when unsure
3. Confirm `uv` with `uv --version` ([install uv](https://docs.astral.sh/uv/getting-started/installation/))
4. Read the ordered candidates with `uv run ~/.pi/agent/skills/fleet/scripts/active_models.py delegation-profile <profile>`. If the command fails, report the error before you launch a worker
5. Apply the caller's model and effort overrides. Restrict candidates to any driver or provider the caller names. If an explicit choice is unavailable, report it and use only a fallback that the caller authorized
6. In T3, load `t3-runtime`. Use `orchestrator_capabilities` to find an enabled provider that can run child tasks for the selected driver and model. If the short catalog omits the model, search by exact ID. Map the effort to the option the model supports

## Brief the worker

Give the worker only its batch context. For each operation, specify an ID, the exact tool, its arguments or their derivation rule, and the evidence you need.

- For shell commands, specify the absolute working directory and where to run them (local shell or `ssh <host>`)
- Mark independent calls for parallel execution. Specify the order for the rest
- If one result determines the next arguments, give the worker that rule. If the next call needs your judgment, inspect the evidence first
- If you need full output, request an authorized artifact or identified chunks

Include these startup rules in the brief.

- Execute calls yourself. Run calls marked parallel concurrently. Leave project edits and worktree changes to the lead agent
- Follow each command to completion. If a command can outlast the shell timeout, save both output streams and the exit code as in `<command> >file 2>&1; echo "exit=$?" >>file`. Then read the file
- Return each command's ID, exit code (or status when it has none), and requested evidence. Copy requested excerpts and relevant errors verbatim. Flag missing or truncated output
- Use a fallback only when its stated trigger occurs and the lead agent supplied the exact action
- Make only the choices assigned in the brief. For other decisions, ask the lead agent and continue independent calls while you wait
- Report only to the lead agent in your final reply. Send no messages to other threads or agents

## Launch and verify

1. Set a concurrency limit within the caller's and harness's limits. Reserve one slot per batch. Launch a fresh worker asynchronously for each ready batch that fits before you wait. As slots open, dispatch the next ready batches
2. Try eligible candidates in profile order. Give each launch attempt a unique ID and ask the worker to acknowledge it. Record the worker handle against that ID
   - In T3, name your thread ID as requester. Include the startup rules followed by the operations in the launch message. Verify the settings before you use the result
   - In other harnesses, verify the settings before you send operations to a new or recovered worker
   - For the last read-only batch before you end your turn, use the T3 launch sequence and the harness's bounded wait. In T3, use `delegate_task` with `mode: "wait"` and `timeoutMs: 45000`. If the wait expires, expect the result later
3. Confirm the launch. If a candidate is unavailable or the harness confirms no worker started and no work ran, try the next candidate. If the launch is uncertain, recover only a worker that uniquely matches the attempt. If uncertainty remains, keep the slot reserved and report the blocked batch and its dependents. Continue independent work within the limit
4. Verify the provider instance, driver, exact model, and effort against the candidate. Use harness metadata. In T3, read the driver from capabilities and the other settings from the returned metadata
   - If a setting differs, verification fails, or the worker refuses the batch, cancel any active worker for that attempt. Discard its result. Before you try the next candidate, apply the Retries section of `SKILL.md` to operations that could have run
   - If no candidate starts, passes verification, and accepts the batch, report why each candidate failed. Unless an explicit choice or uncertain launch blocks the batch, run the remaining safe calls yourself
5. Keep follow-ups that need worker-local state, such as a running command, with the same worker. When the batch and follow-ups finish, close the worker if the harness requires it. Release the slot once the harness releases the worker
