# Archive of the earlier brigade-mode routes

This folder keeps the CU1 routes of `brigade-mode` that came before `nachos`, with the tooling that only they used, for later studies of how the route evolved. It sits outside `authoring/` because the compiler installs every tracked file of a skill folder: an archive inside the skill would reach the agent that runs a brigade.

## What it holds

`sources/` mirrors the folder of the skill at `4ce9ccc7`, the last commit of `main` that held these files:

- `playbooks/`: the routes `arancini`, `bisque`, `carpaccio`, `dolma`, `escargot`, `falafel`, `gravlax`, `halloumi`, `involtini` and `minestrone`, each with its SOPs, diagram and settings
- `scripts/replay/`: the replay of a run, its live page, its recorder and its oracles, with their tests and recordings. The Head Chefs dashboard stayed in the skill, with the three database helpers of `t3.py` that it used
- `references/model.py` and `references/tests/test_model.py`: the status model of `carpaccio`
- `references/drafts/`: the drafts of CU2 and CU3

These routes no longer run: `brigade-mode` routes only to `nachos`. No check runs this code. The relative links of the archived files are historical: they point to files of the skill that moved or no longer exist.

## How the route evolved

| Version | Added | Why |
|---|---|---|
| arancini, 2026-10-12 | Chef, Cooks, DocWriter | The starting design (#613) |
| bisque, 2026-10-13 | A Head Chef above the Chefs | Three Chefs nobody could tell apart (#665) |
| carpaccio, 2026-10-14 | Watchdog, statuses, gates | The run improvised (#773, #778); the route grew from 6,000 to 15,900 words |
| dolma, 2026-10-29 | One Cook per batch | 73 Cooks for 53 batches (#1133) |
| escargot, 2026-11-05 | Fewer reviews, a narrower Watchdog | False alerts of the Watchdog (#1159) |
| falafel, 2026-11-07 | No more Chef | Simplification (#1173) |
| gravlax, 2026-11-10 | Gates stated by purpose, full-send by default | Under full-stop, 8 tasks of 21 never started (#1241) |
| halloumi, 2026-11-21 | Lot map, QA agent | 📍 lines made about 27% of the Head Chef's thread (#1289) |
| involtini, 2026-11-29 | Loop 1 only on a high PR | Serial reviews were too slow (#1311) |
| minestrone, 2026-11-30 | Product Owner, epic council, tool-call delegation | #1314 |
| nachos, 2026-12-09 | 32 fixes from run postmortems | #1379 |
| nachos simplified, 2026-12-09 | Older routes archived here, wave plans only, always full-send, a Watchdog of two checks, T3 mechanics moved to `t3-runtime`, one network rule, tool-call delegation for the Head Chef and the Cook only | About 26,000 words against 3,900 for arancini; most of the excess came from the Watchdog, T3 mechanics and the older routes |
