# Ontology

## QA (qa:)

### Kinds of verification

- **Proof** includes the output of each **Check** that the author ran
- **Proof** comes before **Code review** and **QA**, and replaces neither
- Each **Round** is one pass of **QA** over the **Subject**
- A **Demo** is made from the **Evidence** of the round that QA accepted
- A **Demo** has no **Scenario** and no **Verdict**
- **UAT** is never a step of a **Round**, and no **Verdict** depends on it

### Rounds

- A **Round** tests one **Subject** on one **QA machine**
- A **Round** identifies its **QA target** on the **QA machine**
- An interactive **Scenario** holds a **Desktop reservation** for the **GUI session** on its **QA target**
- A **Driver** acts on the **Surface** of the assigned **QA target**
- An **Evidence transfer** to the **Coordination host** leaves the **Verdict** unchanged
- A **Round** takes its scenarios from the **Current graph**, and a regression round from the **Regression graph**
- A **Round** gives one **Scenario result** to each **Scenario** it runs
- A **Round** keeps its **Evidence** in one **Run folder** on the **QA machine**
- A **Finding** belongs to one **Scenario**, cites its **Evidence** and has one **Severity**
- A **Round** ends with one **Verdict**
- A **Loop outcome** accounts for the **Verdict** of each completed **Round**
- **Verdict publication** records the **Verdict** of a **Round** without repeating its scenarios
- A **Verdict** is derived from each **Scenario result** and from the **Severity** of each open **Finding**

### Scenarios

- A **QA map** holds one **Current graph** and one **Regression graph**
- Each row of the **Current graph** or of the **Regression graph** is a **Scenario**
- A **Scenario** runs on one **Surface**
- Each **Surface** has one **Driver**
- **Promotion** moves a **Scenario** from the **Current graph** to the **Regression graph**
- **Promotion** follows an `ACCEPTED` **Verdict**
