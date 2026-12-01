# Think before you decide

`feel-me` aligns the agent on a task to carry out. The following tools help you collect ideas or examine a decision before you commit.

## Drop your ideas with `brainstorm`

```text
brainstorm
```

Then send your ideas as they come, one message at a time. The agent listens and answers "ok", without analyzing or suggesting anything. Once you have sent everything, ask for the next step, such as a `feel-me` on what you just wrote.

## Get grilled with `grilling`

```text
grill me on my plan to open a second location next spring
```

The agent interviews you in rounds. Each round holds the questions you can answer now, numbered, each with the answer it recommends. Your answers open the next round. The interview ends when no decision is left unexamined, and the agent acts on nothing until you confirm you both understand the plan the same way.

Use `grilling` when you already have a plan and want its weak spots found before you commit.

## Challenge an opinion with `andy-mode ; sparring`

```text
andy-mode ; sparring. Every small business needs its own mobile app.
```

The agent acts as a blunt sparring partner. It restates your claim, says whether it agrees and how sure it is, and separates what it knows from what it guesses. Then it names the assumptions hiding in your claim, where you're partly right, and what evidence would change its mind. It doesn't flatter you, and it holds its position unless you bring a better argument.

## Untangle a decision with `andy-mode ; think`

```text
andy-mode ; think. Should I hire a junior or a senior for my first employee?
```

The agent finds the one uncertainty that would change your decision. It picks a single reasoning method to reduce that uncertainty and tells you which one and why. You get a clearer view of the decision, not a list of every possible angle.

## Research the web with `search-online`

```text
search-online how bakeries in Montreal price custom cakes
```

The agent searches the web and gives the source of each fact, such as a business's own website or an official page. Open at least one source to check the answer instead of trusting it.

**Prerequisite:** the ladder's four levels need T3 Code with the Codex and Pi models, and the Tavily, Firecrawl, and Exa keys. When the agent runs out of levels without an answer, it reports the failure.

**Pitfall:** `feel-me` and `grilling` do different jobs. `feel-me` leads to execution after you say `go`. `grilling` tests an idea without carrying it out.

Next: [Write and edit with the agent](./05-write.md).
