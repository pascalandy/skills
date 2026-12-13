---
description: "Choose the diagram that best shows how components, events, states, or concepts relate, then draw it in an HTML page."
---

# Diagram

1. Name the reader's question and the takeaway. Pick the tool in the table below. Finish when one tool fits the question.

   | The diagram needs | Follow |
   | --- | --- |
   | A brigade process, unless the reader requests another format | [Numbered sequence diagram](#numbered-sequence-diagram) |
   | A static diagram in Mermaid syntax, the default | `playbooks/pele.md` |
   | Mermaid source that GitHub or Obsidian also renders | `playbooks/mermaid.md` |
   | Lanes as straight vertical columns | `playbooks/graphviz.md` |
   | Proof that state rules hold, with the paths that break them | `playbooks/statechart.md` |
   | Values on numeric axes, such as a scatter plot or a line chart | `references/charts-and-data.md`, section Draw a static chart |
   | Clickable nodes, a custom visual metaphor, or pan and zoom | [Hand-drawn](#hand-drawn) |

2. When the request explores, render two or three options on one page. Each option reveals a different fact about the subject, with one line on what it shows. Wait for the user's choice. Otherwise, keep the best option. Finish when one option is chosen.
3. Follow the chosen option's route. Finish when that route's handoff is ready.

## Numbered sequence diagram

Use one self-contained HTML page with an inline SVG. Keep all phases on the same time axis, top to bottom. Use English for a brigade unless the reader specifies another language.

1. Give each participant a fixed column. Repeat the names at the bottom of a long sequence. Highlight the role under discussion and its lifeline. Use the actual agent title, distinct from the ID of the work
2. Use full-width bands for phases and a left margin for step numbers such as `3.9` and `3.10`. Keep numbers stable during review. Label a return with its target step
3. Draw solid arrows for requests, dashed arrows for replies and a short return arrow for work the actor does itself. Keep labels clear of the lines
4. Bound each loop or parallel group by the outermost participating columns. Use a green dashed outline and label what repeats or runs together. Give a correction loop a red dashed outline, a failure condition and a return step. State which results must arrive before work continues
5. Follow the [hand-drawn checks](#hand-drawn). On narrow screens, scroll the diagram as one region. When a PR needs a screenshot, capture the full diagram in a browser with all columns visible and embed the PNG in the PR description alongside a link to the editable source

## Hand-drawn

1. For notation and rendering, read `references/diagram-techniques.md`. Decide what stays visible together and what appears on demand. Finish when one visual grammar explains the main relationship.
2. Build the smallest model that preserves meaning. Add sequencing, filtering, path tracing, or pan and zoom only for a real follow-up question. Keep labels, relationships, and notation primary. Finish when the default view explains the system without interaction.
3. Run shared verification and applicable technique checks. Inspect label collisions, clipped nodes, connector routing, sequence endpoints, keyboard access, and every interactive state. Finish when relationships are legible at both widths and each simplification is stated.

Return the diagram form, main simplifications, and assumptions.
