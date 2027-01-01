# Actors

## QA (qa:)

- PM
  - Role: the user, who watches the demo and does the UAT
  - Responsibilities:
    - decides a finding that stays disputed after two replies
  - Limit: no step of a round waits for the PM, and the demo asks the PM for no verdict
- Author
  - Role: the agent that runs standalone QA. It pins the subject, starts each QA agent, fixes the findings and reports to the PM
  - Responsibilities:
    - names the QA target and drivers in the brief
    - runs the project's checks on the commit before each round, and keeps its own **Proof**
    - checks each report of a QA agent against its evidence before trusting it
  - Limit: never gives the verdict on its own work, and never runs the scenarios in place of a QA agent
- QA agent
  - Role: a fresh agent session on the QA machine, with no implementation context, that drives the app, captures the evidence and gives the **Verdict**
  - Responsibilities:
    - verifies the QA target and holds any desktop reservation until cleanup
    - runs every scenario before it reads any diff
    - opens each file it cites before it reports
    - for a Brigade epic, submits its own QA report and verdict to Brigade and reports to the Head Chef
  - Limit: changes no code, makes no commit, starts no subagent and answers no login or permission prompt
- Code reviewer
  - Role: reads the diff from a base commit, in `review-loop`, and cites `file:line`
  - Limit: never uses the app as its evidence
- Head Chef
  - Role: in a Brigade wave, assigns independent QA and communicates with the PM
  - Note: `brigade skill run` defines this role
