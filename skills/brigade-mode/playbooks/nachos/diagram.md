# CU1. Batches under one Head Chef

For Pascal designing the route in VS Code. The roles chart shows who talks to whom; the [Process](nachos.md#process) table of `nachos.md` gives the steps.

A CU is a use case showing the process between Pascal and the threads. When a role or a link between roles changes, update this chart. Agents executing SOPs do not read this file.

## Roles

```mermaid
flowchart LR
    accTitle: Who talks to whom
    accDescr: Pascal talks only to the Head Chef. The Head Chef launches the Product Owner, the Cooks, the QA agents and the Watchdog. A reviewer answers the Cook or the Product Owner that delegated it. The Watchdog wakes a thread whose last turn failed and alerts the Head Chef.
    PM["Product Manager<br>Pascal, human in the loop"] <-->|"$feel-me questions, answers"| HC[Head Chef]
    subgraph Roles
        PO[Product Owner]
        C[Cook]
        R[Reviewer]
        Q[QA agent]
        W[Watchdog]
    end
    HC <-->|"plan tasks, PM items"| PO
    HC <-->|"batches"| C
    HC <-->|"QA items"| Q
    C <-->|"loop 1, loop 2"| R
    PO <-->|"plan reviews"| R
    W -->|"failed turn, end without report"| HC
```

The chart does not show the tool workers. The Head Chef and each Cook delegate their tool calls to them. It does not show the wakes either: the Watchdog wakes any watched thread whose last turn failed.
