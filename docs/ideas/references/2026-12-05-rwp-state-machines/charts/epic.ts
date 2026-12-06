// The epic issue against the epic closure rule, from qa.cfg
export const title = "Epic";
export const state = (v: any) => {
  if (v.epic === "closed") return "Closed";
  if (v.epic === "replan") return "Open, label needs-replan";
  const tasks = Object.values(v.issue).every((s) => s !== "open");
  const verdicts = [1, 2].every(
    (r) => ["none", "dropped"].includes(v.qa[r]) || v.verdict[r] !== "none",
  );
  const rejected = v.verdict[1] === "rejected" && !(["accepted", "findings"].includes(v.verdict[2]) || v.qa[2] === "dropped");
  const findings = [1, 2].every((r) => ["none", "closed"].includes(v.finding[r]));
  if (!tasks) return "Open: a task is open";
  if (!verdicts) return "Open: a QA task has no verdict";
  if (rejected) return "Open: rejected, no passing QA task after it";
  if (!findings) return "Open: a finding is open";
  return "Open: the closure rule is true";
};
export const step = (action: string, from: any, to: any) => {
  if (to.epic === "closed" && from.epic !== "closed") return "the PO closes it at the sync of a wave review";
  if (action === "Merge") return "a task merges";
  if (action === "QaVerdict") return `the QA agent gives the verdict ${to.verdict[2] !== from.verdict[2] ? to.verdict[2] : to.verdict[1]}`;
  if (action === "Waive") return "the PM waives a QA task";
  if (action === "TriageSync" || action === "ReviewSync") return "the PO adds the fix task and the re-QA task";
  if (action === "RecheckPass") return "the QA agent closes the finding";
  if (action === "WaiveFinding") return "the PM waives the finding";
  return null;
};
export const group = (v: any) => (v.epic === "closed" ? "end" : "open");
export const colors = { open: "blue", end: "tan" };
