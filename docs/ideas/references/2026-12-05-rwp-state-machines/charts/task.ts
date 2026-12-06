// One task, from task.cfg or drop.cfg
export const title = "Task";
const mine = (v: any) => v.job[1] === "a";
export const state = (v: any) => {
  const issue = v.issue.a;
  if (issue === "closed") return "Done";
  if (issue === "dropped") return "Dropped";
  if (v.stop.a === "impediment") return "Stopped: 0-impediment";
  if (v.stop.a === "replan") return "Stopped: needs-replan";
  if (mine(v) && v.pc[1] === "working") return "In work";
  if (mine(v) && v.pc[1] === "claimed") return "Todo, an executor has it";
  return "Todo";
};
export const step = (action: string, from: any, to: any) => {
  if (action === "Claim") return "an executor takes the task [it is ready]";
  if (action === "Begin") {
    if (to.stop.a === "impediment") return "a needs check fails";
    if (to.pc[1] === "working") return "the executor starts the work [still ready, needs pass]";
    return "the executor leaves the task [not ready any more]";
  }
  if (action === "Replan") return "the work needs a change to the plan";
  if (action === "ClearStop") return "who resolves the cause removes the label";
  if (action === "Merge") return to.issue.a === "closed" ? "the PR merges" : null;
  if (action === "DropSync") return "the PO drops the task [no executor has it]";
  return OTHER[action] ?? null;
};
// Steps that change no state of the chart: a bug path still needs their words
const OTHER: Record<string, string> = {
  Handoff: "the PO hands off the wave",
  Pick: "an executor reads that the task is ready",
  ReviewStart: "a wave review starts",
  ReviewTrim: "the wave review continues",
  ReviewAsk: "the PO asks the PM to approve the wave review",
  PmApprove: "the PM approves the wave review",
  ReviewSync: "the wave review closes the wave, and the task is carried",
};
export const group = (v: any) =>
  ["closed", "dropped"].includes(v.issue.a) ? "end" : v.stop.a !== "no" ? "stopped" : "open";
export const colors = { open: "blue", stopped: "orange", end: "tan" };
