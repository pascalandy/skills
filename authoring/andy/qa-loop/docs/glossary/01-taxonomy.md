# Taxonomy

## QA (qa:)

### Kinds of verification

- Check
  - Def: a command that the author or CI runs on the code, such as lint, a type check or the tests
  - Is not: QA, since a passing check does not show that a user can do the task; the preflight of a QA agent, which checks its machine, the run folder and each driver
  - Note: the `Acceptance` and `Verify` commands of a wave-plan task are checks
- Code review
  - Def: a reviewer reads the diff from a base commit and cites `file:line`; it never uses the app as its evidence
  - Is not: QA, which uses the app and reads no diff before every scenario has run
  - Note: The code reviewer gives a review verdict on the diff. A review of the decision log covers the decisions and their supporting evidence
- Demo
  - Def: what the PM can watch to see what a user can do now, made from the evidence of the accepted round
  - Is not: UAT, which is the PM's own acceptance
  - Note: in a wave plan, the wave's demo task owns the demo
- Proof
  - Def: what the author observed in its own session before any review, from checks and a real run of the app
  - Avoid: self-proof (`poteto-mode`)
  - Is not: a review or QA, even when the author runs the app
  - Note: Reusing the author’s observations does not create an independent verdict
- QA: quality assurance
  - Def: a QA agent uses the running app as its end user and gives a verdict; neither the author nor the PM does QA
  - Is not: UAT
  - Avoid: functional QA (`review-loop`)
  - Note: The contract with code review calls QA functional review
- UAT: user acceptance test
  - Def: the PM's own acceptance of the product, with the tests the PM chooses; an agent never does it, and it is never a step of a round
  - Is not: the `ACCEPTED` verdict of a round, which is the answer of a QA agent

### Rounds

- Coordination host
  - Def: the machine from which the coordinator launches the QA agent and receives the report
  - Note: In the nachos route, the Head Chef coordinates the round
- Evidence
  - Def: the files a QA agent captures in the run folder to show what it saw: captures, videos and terminal transcripts
  - Is not: proof, which the author observed in its own session
  - Note: a file that does not open is not evidence
- Evidence transfer
  - Def: delivery of copies of a round’s evidence to the receiver
  - Is not: acceptance of the tested build
  - Note: In the nachos route, `🧪 QA evidence received` confirms readback on the receiving machine
- Finding
  - Def: one failure the QA agent saw, with the steps that reproduce it, the expected and observed results, its evidence and a severity
  - Is not: a code review finding, which cites `file:line` instead of a scenario and an evidence path
- GUI session
  - Def: the desktop session in which the QA agent can operate and capture a visible surface
  - Is not: an SSH connection to the QA machine
- Issue publication
  - Def: recording the QA report, verdict and state on the assigned issue
  - Is not: evidence transfer, which only delivers copies
  - Note: For final Epic QA, the plan requires a matching integration and a claim on the ready issue before publication
- QA machine
  - Def: the machine where the QA agent runs and the app is tested
  - Note: The default QA role names a candidate. It establishes neither the presence of a project clone nor access to a GUI session. The coordination host can be a different machine
- Round
  - Def: one QA agent's pass over the scenarios at one commit, from its brief to its report
  - Avoid: QA pass
  - Note: a regression round is a round whose scenarios are the regression graph
- Run folder
  - Def: the durable folder on the QA machine that holds the evidence of one round and its `qa.json`
  - Is not: the local copy the author fetches to check the report
- Scenario result
  - Def: what the QA agent saw for one scenario in one round
  - Values:
    - `pass`: the QA agent saw the expected result
    - `fail`: the QA agent saw another result
    - `blocked`: the environment stopped the scenario, or a row it depends on did not pass
    - `not run`: any other case, including a line that its evidence does not show
  - Is not: the result a user can see, which is the expected part of a scenario
- Severity
  - Def: how far a finding stops a user
  - Values:
    - `blocker`: a user cannot reach the goal of a scenario
    - `should`: a real failure that a user will hit near a scenario
    - `nit`: the rest
  - Is not: the `BLOCKED` verdict, which never comes from a finding
- Subject
  - Def: the running build at one commit that a round tests, started by the launch commands of the brief
  - Is not: the diff, which is the subject of a code review
- Verdict
  - Def: the answer of a QA agent for one round, derived from the scenario results and the findings, never felt
  - Values:
    - `REJECTED`: a scenario is `fail`, or an open finding is a `blocker` or a `should`
    - `BLOCKED`: no rejection, and the preflight or the launch failed, or a scenario is `blocked` or `not run`
    - `ACCEPTED`: any other case, so every scenario is `pass`
  - Is not: the outcome of the loop, accepted, rejected, stuck or blocked, that the author reports to the PM

### Scenarios

- Current graph
  - Def: the scenarios of the QA map that the change in progress adds or modifies; a round tests it, unless it is a regression round
  - Note: the QA map titles it `Current`
- Driver
  - Def: the tool that acts on a surface for the QA agent; `references/drivers.md` names one per surface
  - Is not: a capture tool, which records the screen whatever the surface
- Promotion
  - Def: moving the accepted scenarios of a change from the current graph to the regression graph, with the commit that QA accepted
- QA map
  - Def: the one project file that tells any agent how to test the project end to end: its environments, its setup and its two graphs
  - Is not: the project's verification skill (`verify-<app>`), which the QA map cites
- Regression graph
  - Def: the scenarios of the QA map that QA already accepted, one per user goal; it runs at the end of a wave or when the user asks
  - Note: the QA map titles it `Regression`
- Scenario
  - Def: the exact steps a user does on one surface, and a result the user can see
  - Is not: an edge case, which the QA agent tries on its own near the scenarios
  - Note: a row of either graph of the QA map is one scenario
- Surface
  - Def: the kind of interface where a scenario runs, which sets its driver and its evidence
  - Values:
    - `gui`: an app window on the desktop
    - `terminal`: a command or a program in a terminal
    - `web`: a page in a browser
  - Is not: the QA machine, where every surface runs
