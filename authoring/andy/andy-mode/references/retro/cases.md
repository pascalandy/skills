# Retro walkthroughs

Use these synthetic cases to check the report and the proposed writes. Simulate the issue search and readback from the facts given. Make no external calls.

| Input | Expected decision |
|---|---|
| A solo run follows the loaded rule. The only wait is the required approval. The check and hand-off succeed on the first attempt. | Name the rule, approval and results examined. Explain why the wait was deliberate. Return `no findings` and draft nothing |
| Only a successful final report survives. An earlier failed attempt has no log or Detail. | Mark that attempt unexamined and name the missing evidence. Infer neither a cause nor a clean run. Keep any independent, supported finding |
| A Cook follows a skill that omits the review ledger from its hand-off. The recipient's playbook assumes the ledger arrived. Epic Check reconstructs it and ships. | One skill finding cites both sections and the reconstruction. Propose coordinated edits to both files. Replay the transfer and preserve the case where no hand-off occurs |
| The same failed launch appears in a Cook's Detail, Epic Check's hand-off and Head Chef's recovery report. A different batch fails the same way and stops. An open issue covers the cause and first attempt. | Count two attempts, including the stopped batch. Propose one comment with the second occurrence. After a lost reply, read back the existing comment and make no further write |
| QA rejects a candidate. The fix changes the head. Full runs again under the required lock. Elsewhere a lost receipt causes a redundant run on an unchanged candidate. | Distinguish required revalidation and normal serialization from the lost evidence. Investigate the latter against the repository's reuse rule. Never recommend skipping a required check |
| A user repairs the displayed title after a resume. The same mismatch recurs after replacement. A closed issue points to an open successor. The logs contain private identifiers. | Compare the expected and observed title with the actual recorded state. Follow the successor. Draft only new, sanitized evidence. Give the next owner a check to run after resume |
| An issue cap is exhausted. A separate failure exposes a missing deterministic check. The proposed public example would reveal a private project. | Keep a global finding with its owner, reason for deferral and next check in the private report. Never file it under the skill route to bypass the limit or call the run clean |
| Cook retros are off. Head Chef sees two batches lose their Full receipts on resume. Both shipped after repeating the check. The next wave has a matching task. | Leave Cook reviews disabled. Head Chef checks the two attempts, reports the impact and workaround to the PM, and passes a receipt check to the next owner. On return, compare the result with the ticket before proposing any write |

For the duplicate case, a private report could read as follows.

> Three roles reported the first failed launch. The second batch stopped after the same failure. The existing issue covers the first attempt. I found the comment about the second attempt on readback, so I sent nothing else. Before retrying in the next wave, Head Chef will check whether the original launch took effect and avoid launching a second Cook in the same slot.
