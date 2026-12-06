// The QA task of an epic and its re-QA task, from qa.cfg
export const title = "QA task and re-QA task";
const one = (v: any, r: number) => {
  const verdict = v.verdict[r];
  switch (v.qa[r]) {
    case "none":
      return "Not planned";
    case "open":
      return "Todo";
    case "taken":
      return "In work";
    case "labelled":
      return `Verdict ${verdict}, issue open`;
    case "closed":
      return `Done: ${verdict}`;
    default:
      return "Dropped: waived by the PM";
  }
};
// A scenario with no rejection has one QA task, so its chart is flat
export const state = (v: any) =>
  v.qa[2] === undefined ? one(v, 1) : { "QA task": one(v, 1), "Re-QA task": one(v, 2) };
export const step = (action: string, from: any, to: any) => {
  if (action === "QaTake") return "the QA agent takes it [the tasks that it tests are merged]";
  if (action === "QaVerdict") {
    const round = from.verdict[1] !== to.verdict[1] ? 1 : 2;
    return `the QA agent sets the label of the verdict ${to.verdict[round]}`;
  }
  if (action === "QaClose") return "the QA agent closes the issue";
  if (action === "Waive") return "the PM waives it";
  if (action === "TriageSync" || action === "ReviewSync")
    return from.qa[2] !== to.qa[2] ? "the PO adds the re-QA task [the verdict is rejected]" : null;
  return null;
};
