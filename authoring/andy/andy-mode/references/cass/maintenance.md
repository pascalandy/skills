# CASS maintenance and recovery

The installed binary remains authoritative. Recheck the relevant command in `cass capabilities --json` and `cass robot-docs` before acting

## Maintenance workflow

Use this workflow when asked to maintain or update CASS. For a narrower request, run only the requested operation and its prerequisites and verification. An index-refresh request does not authorize a CLI upgrade

### 1. Set scope and capture the baseline

Default to the current machine. Record its hostname and the expected providers and sources. A local maintenance run does not maintain other machines. For a fleet request, name the included machines, preserve explicit exclusions, and follow the active machine-access rules before connecting. When an operations runbook defines one aggregation host, run collection and indexing there. Remote machines are session producers and do not require a CASS installation or local index

A CASS maintenance request authorizes a stable CLI upgrade and incremental indexing on the included machine. Reuse existing approval; otherwise obtain approval before editing this skill's source or CASS configuration, cleanup, a full rebuild, a model change, or remote synchronization. Permission to sync names the source machines and remains subject to their access rules

Create an absolute log directory in the configured temporary location and save each long command's output there. Keep this work in the current thread. For an existing indexing, sync, or watch process, observe its progress and errors instead of starting another. Wait for it to finish or report that it blocks maintenance; replace the binary only when no CASS process is active. Follow every process you start through completion and keep the user informed

Capture the pre-use gate's [version](../../playbooks/cass.md#1-check-the-version) and [structural evidence](../../playbooks/cass.md#2-pass-the-structural-gate) without following its refresh or repair recommendations yet. Resolve the executable with `command -v cass` and record active processes, including `cass index --watch`. Also read

```bash
cass sources list --json
cass stats --json --by-source
```

Record conversation counts before and after indexing, with provider and source breakdowns where available. A failed or timed-out count is a verification gap, not zero. Require evidence in command output; exit code zero alone does not prove a step succeeded

### 2. Update the CLI when authorized

Follow [installation and upgrades](#installation-and-upgrades), then verify the version and executable actually used. Check command compatibility as the pre-use gate requires. Preserve this baseline before indexing

### 3. Check source coverage and handle approved synchronization

Check that the expected local provider paths exist and that configured remote sources cover the requested machines. Inventory custom profiles and agent homes used by launchers, including T3, plus archived session roots. Collect explicit session stores rather than provider homes that contain authentication files. Use `cass sources list --json`, the `remote_source_sync` section of `cass status --json`, and local mirror evidence. A healthy local index does not prove that remote sources were synchronized or that recent sessions were ingested

For approved remote synchronization, select each included source by the name returned by `sources list`. Keep indexing separate so transfer failures can be assessed first

```bash
cass sources sync --source SOURCE_NAME --no-index --json
```

Check each sync result for transferred files, failures, and source or mirror gaps. A configured source, an existing directory, or a `last_sync` timestamp alone does not prove a successful transfer. Use `--all` only when every configured source is authorized and included. Do not add sources or broaden paths as an implicit repair

For a live SQLite store, require a consistent snapshot that includes committed WAL data. Copying only its main file is insufficient. Keep this transport separate from indexing and verify its result. Follow the deployment's guarded command when it owns locking, source validation and consistent snapshots

If an expected source is missing, inaccessible, or partially synchronized, skip step 4 for that data directory and report indexing as blocked. Continue only work on separate data directories whose source checks passed. Preserve the archive and provider logs. If remote sync is outside the request, report its state without running it

### 4. Refresh incrementally

For a data directory whose source checks passed, use the incremental command in [Refresh when needed](../../playbooks/cass.md#3-refresh-when-needed). For requested maintenance or refresh, run it even when the structural gate passes: that gate does not prove recent sessions are ingested. Follow its bounded retry and diagnosis rules

Compare the captured counts, explain every decrease, and report errors or quarantined conversations. A missing initial index or a proposed full rebuild follows [initial indexing](#initial-indexing) only after the approval required above; a routine refresh stays incremental

An approved version migration may require one lexical full rebuild even when an index already exists. Check the release contract, preserve and qualify a restore first, and require complete source coverage before that one-time transition. Record completion separately from routine refreshes. If indexing is deferred to a scheduled run, keep the transition pending and do not perform a rehearsal index on another host

### 5. Prove the result and report

Run `cass health --json`, then require the structural gate to pass in `cass status --json`. Complete the [functional gate](../../playbooks/cass.md#4-pass-the-functional-gate-after-a-setup-change) when a setup change or version drift requires it

Once the pre-use gate passes, search for a known recent session from each required source or provider and expand an exact hit using the search workflow's coordinates. Verify its date and provenance as well as its content. Counts and a healthy status do not replace this search-and-read proof

For central aggregation, report each producer machine separately even though one host runs CASS. Verify older preserved history through a supported archive search/read or restore path before retiring another aggregation copy. A source sync does not preserve an entire canonical archive. Logical import into a new database is not an archive merge. Retain separate historical archives when merging has no supported contract

Report one row per machine: status, version before and after, conversation counts, local and remote coverage, search-and-read evidence, active processes, unresolved findings, and absolute log paths. Mark each machine as completed, completed with reservations, or blocked; the overall verdict is the least successful included result. Name omitted or excluded machines so the report does not imply they were maintained

Maintenance is complete when the checked stable version is running, expected sources are accounted for, incremental indexing and the required checks pass, recent retrieval is proven, no maintenance process remains active, and every warning is resolved or explicitly accepted. For a narrower request, apply only the relevant completion criteria and name the steps not performed. Report a blocked step with its evidence instead of claiming completion

## Installation and upgrades

Under the [route's install and upgrade rule](../../playbooks/cass.md#non-negotiable-rules), compare the installed version with the latest stable release. Force a fresh check instead of relying on the update-check cache

```bash
cass upgrade --check --force --json
```

An update-available exit code is not a failed check; read the reported versions. When `is_newer` is true and the upgrade is authorized, `cass upgrade --yes` runs the checksum-verified installer without a prompt. When the upgrade command is unavailable, use the verified installer under the same authorization

```bash
curl -fsSL https://raw.githubusercontent.com/Dicklesworthstone/coding_agent_session_search/main/install.sh \
  | bash -s -- --easy-mode --verify
```

Re-run `cass --version` and the mandatory pre-use gate, including its functional gate, after installation or upgrade. When the new version differs from the version the skill is verified against, recheck the skill and update its source

## Initial indexing

If `cass status --json` reports `initialized=false` and recommends `cass index --full`, build the initial archive once

```bash
cass index --full --json --no-progress-events
```

Require `success=true`, then restart the pre-use gate. Do not use `--full` for later refreshes

## Connector indexing

The mandatory pre-use gate owns routine refresh. Outside that gate, prefer connector-bounded indexing for diagnosis or maintenance. After initial indexing, a full rebuild is a recovery operation, never a routine pre-use step

Common local roots include

```text
Codex       ~/.codex/sessions
Pi          ~/.pi/agent/sessions
Claude Code ~/.claude/projects
Claude app  ~/Library/Application Support/Claude/claude-code-sessions
Claude app  ~/Library/Application Support/Claude/local-agent-mode-sessions
OpenCode    ~/.local/share/opencode
```

Target one root when diagnosing a connector

```bash
cass index --watch-once /absolute/provider/root --json --no-progress-events
```

A targeted path can still trigger an archive-wide lexical refresh. Monitor the one process with a time budget. Stop only when it exits, an explicit abort policy fires, or `cass status --json` reports `stalled` with corroborating evidence

When the structured error identifies an incomplete scan, CASS keeps the committed work. Repeat the idempotent targeted scan once. Exit 7 means another process holds the lock. Wait for it before starting another run. Exit 9 is a general error. Inspect `err.kind` before deciding what to do. Compare provider counts before and after a retry

### Large archives on macOS

CASS releases can regress because its SQLite and lexical-index dependencies move quickly. When a scan stops reporting progress

1. Read `cass status --json`, including `rebuild_progress`
2. Confirm whether the database fingerprint or conversation count still advances
3. Inspect process CPU and memory
4. Check the current upstream issue before applying an old workaround. `cass robot-docs recipes` maps known stall signatures to their issues
5. Stop only when evidence shows a wedge or an explicit abort policy fires

### OpenCode first import

OpenCode stores current sessions in `~/.local/share/opencode/opencode.db`. A first import can take hours because CASS decodes the full `message` and `part` tables before yielding conversations

For a known large first import, verify current upstream guidance and run a bounded foreground job with false stall detection disabled

```bash
CASS_INDEX_STALL_DETECT_SECS=0 \
CASS_INDEX_STALL_ABORT_SECS=0 \
cass index --watch-once "$HOME/.local/share/opencode" --json --no-progress-events
```

Do not treat `current=0`, `total=0`, and high CPU as proof of deadlock during this phase. Confirm that the process is alive and that the installed release still has the documented long-scan behavior

After import, prove OpenCode coverage with both archive counts and a filtered search

```bash
cass search "known OpenCode topic" --agent opencode --robot --mode lexical --no-maintenance --limit 5 --fields summary
```

## Derived-index repair

Do not rebuild solely because index age exceeds the default 30-minute threshold

If the canonical database is readable but the lexical index remains unusable or its fingerprint differs after the bounded refresh loop, start with read-only diagnosis

```bash
cass triage --json
cass doctor --json --check
cass doctor repair --dry-run --json
```

On a multi-GB archive, `doctor --check` can take several minutes despite the "few seconds" in `robot-docs recipes`. Its stderr heartbeat names the last completed phase. Run it in the background with a time budget. It defers the full-page integrity probe above its size limit, so warnings that report unchecked integrity or coverage do not signal damage

A `repair-previously-failed` health class comes from a marker under `doctor/failure-markers/`. Read it before acting. When its `applied_actions` is empty and `user_data_modified` is false, the earlier repair changed nothing. The marker only blocks a repeated mutating repair

Treat a dry run as authorized only when it returns a non-empty plan fingerprint and explicit actions. If it returns no plan, reports unchecked archive coverage, or requests operator review, stop without mutation

Before applying a plan

- confirm every action affects derived assets only
- obtain user approval for the mutating repair
- run the exact apply command emitted by the immediately preceding dry run
- restart the mandatory pre-use gate and require every gate to pass

Never invent or reuse a plan fingerprint

## Corrupt archive recovery

Before replacing a corrupt archive

- Record the data directory from `cass status --json`
- Move the entire directory to a timestamped backup path rather than deleting it
- Attempt CASS's read-only archive recovery first
- Rebuild from provider logs only when archive recovery cannot proceed
- Keep the backup until coverage is proven non-decreasing

## Shared-agent distribution

The CLI binary is shared through the shell `PATH`. Each agent also needs the andy-mode skill, which carries the `cass` route, in its own skill directory. `just install-skills` ships the skill to each machine it runs on, but does not install the `cass` binary, which each machine needs separately

Edit only the managed source at `authoring/andy/andy-mode/` in `pascalandy/skills`, then follow that repository's `AGENTS.md` to regenerate and install the copies. Never edit an installed copy
