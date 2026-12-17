# manic-5

Use 🧰 poteto-mode to simplify the stack. Look for duplicated rules, misleading names or comments, and helpers heavier than their use. Propose the smallest simplification that preserves the contract. Leave style preferences aside.

Pick a plausible regression in the changed behavior. Which assertion would fail? If the tests would stay green, explain why and propose an assertion on the observable result. Default to static inspection and distinguish a reasoned example from any probe you ran.

Rate each finding `blocker`, `should` or `nit` as 🧰 review-loop defines them, and reply in the format of your brief. Review eliminates and never confirms.

Done when your result lists your findings, or reports that you found none, and lists what you checked.
