# Glossary

This glossary is for Pascal designing a brigade. It describes the live route, nachos.

## Roles

Pascal decides product scope as Product Manager. The primary roles are Head Chef and Cook. Epic Check is a Cook specialization. The supporting roles are QA, Reviewer, Watchdog and Tool-call delegate. Support describes the assignment. A required verdict can block delivery.

| Name | Why this name | Renamed from |
|---|---|---|
| Executive Chef | The user as a CTO. Oversees several kitchens, one per project. No route uses it yet | New |
| Product Manager | The user managing one project. Decides what to build and why, and has the last word | Not renamed. The user, USER in the CU diagrams |
| Product Owner | Retired. Head Chef maintains the plan and handles triage and wave review. Epic Check closes eligible Epic issues. Historical runs may show this name or Planner | Planner |
| Head Chef | Owns planning, triage, wave review and plan PRs, splits batches, creates each Cook's worktree and launches its Cook. Settles a gate doubt itself; only a hard stop goes to the Product Manager, never a merge permission | New |
| Cook<n> | Owns one worktree and stack, implements each card, writes docs and runs the first review loop. For a closing stack it hands over to Epic Check | COD<n> |
| Epic Check Cook | Fresh successor in the same slot. Owns the Epic council, requests independent QA, runs Full, fixes issues, merges and certifies delivery. Closes the Epic issue when all closure conditions hold | New |
| Watchdog | The Head Chef's hidden delegate, scheduled in its own thread. Wakes a thread whose last turn failed, and reports a failure that persists or a thread that ends without its report | New |
| QA | The Head Chef’s independent delegate. Tests the closing revision against acceptance criteria and scenarios. The Cook receives the verdict through the Head Chef. Published findings go to Head Chef for triage | QA agent |
| Reviewer | Reviews a frozen change and reports findings and a verdict | New |
| Tool-call delegate | Performs bounded work for its lead | New |

## Barrages

| Barrage | What it checks | Replaces |
|---|---|---|
| manic-1 | Every change, looking for a reason to reject it or anything overkill. An angle of loop 1 on each high PR | ADV<n> |
| manic-2 | What the stack could break. Includes a premortem that assumes it merged and broke something a week later. An angle of loop 1 on each high PR | BLAST<n> |
| manic-3 | Whether the docs match the changed behavior. An angle of loop 2 on the whole stack | RDOC<n> |
| manic-4 | Nothing. It was never built, because of a design miscalculation. `$brigade ; nachos ; manic-4` runs the route in fast track: the Cook implements, and no docs step or loop runs | fast track |
| manic-5 | Polishes the final stack: duplication, misleading names or comments, heavy helpers, implementation-bound tests and scattered rules. An angle of loop 2 on the whole stack | PRIS<n> |

## Courses

Each use case takes one course. Each version of a use case takes the next unused name of its course, in alphabetical order. A name becomes a route only when its playbook folder exists. The courses follow the order of a French meal.

| Course | Use case | Active | Reserved names |
|---|---|---|---|
| appetizers | CU1 | nachos | onigiri, pakora, quiche, rillettes, sashimi, tartare, vichyssoise, wonton, yakitori |
| mains | Not assigned | None | alfredo, bourguignon, cassoulet, enchilada, fondue, gnocchi, jambalaya, kebab, linguine, moussaka, poutine, quesadilla, ratatouille, souvlaki, teriyaki, udon, vindaloo, wellington, yakisoba |
| cheeses | Not assigned | None | asiago, brie, burrata, camembert, cheddar, edam, emmental, fontina, gouda, havarti, manchego, mozzarella, oka, parmesan, provolone, raclette, ricotta, roquefort, stilton, taleggio |
| desserts | Not assigned | None | affogato, baklava, brownie, cannoli, clafoutis, dacquoise, financier, flan, gelato, halva, macaron, madeleine, meringue, nougat, pavlova, profiterole, religieuse, sabayon, tiramisu, vacherin |
