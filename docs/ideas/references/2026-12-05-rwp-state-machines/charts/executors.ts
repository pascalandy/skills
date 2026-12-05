// Who works on each task of Wave.parallel.cfg
export const title = "Two implementers and two tasks";
const on = (v: any, task: string) => {
  if (v.issue[task] === "closed") return "merged";
  const at = (pc: string) => [1, 2].filter((i) => v.job[i] === task && v.pc[i] === pc);
  const working = at("working");
  if (working.length === 2) return "implementers 1 and 2 work on it";
  if (working.length === 1) return `implementer ${working[0]} works on it`;
  const near = [...at("picked"), ...at("claimed")];
  return near.length ? `open, wanted by ${near.length} implementer${near.length > 1 ? "s" : ""}` : "open";
};
export const state = (v: any) => `Task a: ${on(v, "a")}. Task b: ${on(v, "b")}`;
export const step = (action: string, from: any, to: any) => {
  if (action === "Handoff") return "the PO hands off the wave";
  if (action === "Pick") return "an implementer reads that a task is ready";
  if (action === "Claim") return "an implementer assigns the issue to the shared login";
  if (action === "Begin") return "an implementer reads the issue again and starts";
  if (action === "Merge") return "a PR merges";
  return null;
};
