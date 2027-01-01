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
- A **Round** can cover the **Current scope**, the **Regression scope** or a specific user goal
- A **Round** gives one **Scenario result** to each **Scenario** it runs
- A **Round** keeps its **Evidence** in one **Run folder** on the **QA machine**
- A **Finding** belongs to one **Scenario**, cites its **Evidence** and has one **Severity**
- A **Round** ends with one **Verdict**
- A **Loop outcome** accounts for the **Verdict** of each completed **Round**
- **Verdict publication** records the **Verdict** of a **Round** without repeating its scenarios
- A **Verdict** is derived from each **Scenario result** and from the **Severity** of each open **Finding**

### Scenarios

- A **Test procedure** supplies one **Scenario** per selected test
- A **Scenario** can depend on another **Scenario** in the same **Test procedure**
- The **Regression scope** includes the **Current scope**
- A **Scenario** uses one or more surfaces, each **Surface** with its own **Driver**
