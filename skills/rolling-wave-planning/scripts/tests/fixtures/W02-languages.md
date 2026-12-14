---
id: W02
status: ready
active: true
skill_version: "5.0.0"
executor: agent   # agent | human | tbd
---

# W02: Languages

## Goal
Choose Français
## Exit criteria
- [ ] Choice survives restart
## Epics

### E04: Locale → #4
- Traces: BC §1
- Problem: English only
- Outcome: French
- Full check: just full
- Executor: agent

#### E04-T01: Language picker → #41
- Kind: feature · Executor: agent · State: todo
- Today: English
- After: Français
- Traces: D001
- Contract: locale
- Acceptance:
  - [ ] Select Français
- Verify: just fast
- Out of scope: billing
- Traps: accents
- Ready review: Coordinator
- Steps:
  - [ ] E04-T01-S1: API
  - [ ] E04-T01-S2: UI
```json
{"id": "E04-T01", "blocked_by": [], "needs": [], "touches": ["src/0"]}
```
#### E04-T02: French fallback → #42
- Kind: feature · Executor: agent · State: todo
- Today: English
- After: Français
- Traces: D001
- Contract: locale
- Acceptance:
  - [ ] Select Français
- Verify: just fast
- Out of scope: billing
- Traps: accents
- Ready review: Coordinator
```json
{"id": "E04-T02", "blocked_by": [{"id": "E04-T01", "why": "contract"}], "needs": [], "touches": ["src/1"]}
```
#### E04-T03: Persistence → #43
- Kind: feature · Executor: agent · State: todo
- Today: English
- After: Français
- Traces: D001
- Contract: locale
- Acceptance:
  - [ ] Select Français
- Verify: just fast
- Out of scope: billing
- Traps: accents
- Ready review: Coordinator
```json
{"id": "E04-T03", "blocked_by": [{"id": "E04-T01", "why": "contract"}], "needs": [], "touches": ["src/2"]}
```
#### E04-QA1: Test → #45
- Kind: qa · State: todo · Verdict: —
- Procedure: qa
- QA scenarios:
  - [ ] FR-01 Choose Français
- Final epic QA: combined
- Context: Languages
- Traces: FR-01
- Output after the QA issue is ready: Relay the verdict and scenario results.
- Record owner: local
- Evidence handoff: report
- Ready review: Coordinator
```json
{"id": "E04-QA1", "verifies": ["E04-T01", "E04-T02", "E04-T03"], "needs": []}
```
## Demo
#### W02-DEMO: Show → #49
- Kind: demo · Executor: agent · State: todo
- Procedure: demo
- Today: English
- After: Français
- Traces: D001
- Contract: locale
- Acceptance:
  - [ ] Select Français
- Verify: just fast
- Out of scope: billing
- Traps: accents
- Ready review: Coordinator
```json
{"id": "W02-DEMO", "blocked_by": [{"id": "E04-T02", "why": "contract"}, {"id": "E04-T03", "why": "contract"}], "needs": [], "touches": ["demo"]}
```
