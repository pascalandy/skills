// One finding and its fix task, from finding.cfg
export const title = "Finding";
export const state = (v: any) => {
  const finding = v.finding[1];
  const fix = v.issue.f1;
  if (finding === "none") return "No finding";
  if (finding === "closed") return "Closed";
  if (finding === "recheck") return "Open, label qa-recheck";
  if (fix === "none") return "Open, no fix task";
  return fix === "closed" ? "Open, fix task merged" : "Open, fix task todo";
};
export const step = (action: string, from: any, to: any) => {
  if (action === "QaVerdict") return to.finding[1] === "open" ? "the QA agent files it" : null;
  if (action === "TriageSync") return "the PO adds the fix task";
  if (action === "ReviewSync") {
    if (to.finding[1] === "recheck") return "the wave review finds it Fixed";
    return from.issue.f1 !== to.issue.f1 ? "the PO adds the fix task" : null;
  }
  if (action === "Merge") return from.issue.f1 !== to.issue.f1 ? "the fix PR merges" : null;
  if (action === "RecheckPass") return "the reproduction passes: the QA agent closes it";
  if (action === "WaiveFinding") return "the PM waives it: the PO closes it as not planned";
  if (action === "RecheckFail") return "the reproduction fails: the fix task opens again";
  return null;
};
export const group = (v: any) => (v.finding[1] === "closed" ? "end" : "open");
export const colors = { open: "blue", end: "tan" };
