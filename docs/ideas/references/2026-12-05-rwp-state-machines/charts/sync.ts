// The sync of one task between the wave file and its GitHub issue
export const title = "Sync of one task";
export const state = (v: any) => {
  if (v.issues === 0) return "No issue";
  if (v.issues > 1) return "Two issues for one ID";
  if (!v.heading) return "Issue on GitHub, number not in the wave file";
  if (!v.committed) return "Number in the wave file, not committed";
  if (v.lost) return "Synced, and a check of the executor is lost";
  return v.ghBody === v.brief ? "Synced" : "The brief changed";
};
export const step = (action: string, from: any, to: any) => {
  if (action === "Create") return "the PO creates the issue [the lookup found none]";
  if (action === "WriteNumber") return "the PO writes the number in the heading";
  if (action === "Commit") return "the PO commits the plan";
  if (action === "EditBrief") return "the brief changes";
  if (action === "WriteBody") return "the PO writes the issue body again";
  if (action === "Stop" && from.heading && !to.heading)
    return "the PO session stops, and a new checkout has no number";
  if (action === "Stop") return "the PO session stops";
  if (action === "Lookup")
    return to.po === "found" ? "the lookup finds the issue" : "the lookup finds no issue";
  if (action === "Age") return "other issues arrive";
  if (action === "ReadBody") return "the PO reads the issue body";
  if (action === "Tick") return "an executor checks a box in the issue body";
  return null;
};
export const group = (v: any) => (v.issues > 1 || v.lost ? "bad" : "ok");
export const colors = { ok: "blue", bad: "pink" };
