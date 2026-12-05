// The last wave review of Lifecycle.cfg, and the task that is not finished
export const title = "The last wave review";
export const state = (v: any) => {
  const open = [1, 2, 3, 4, 5].filter((w) => ["proposed", "planned", "active"].includes(v.status[w])).length;
  const task = v.ended ? "the task is finished" : v.loc === 0 ? "no wave file has the task" : "the active wave has the task";
  if (open === 0) return `No open wave: ${task}`;
  return `${open === 1 ? "The last wave" : "More than one wave"} is open: ${task}${v.review ? ", in review" : ""}`;
};
export const step = (action: string) =>
  ({
    StartReview: "the wave review starts",
    Finish: "the task is finished",
    Close: "the wave review closes the wave",
    Drop: "the wave review drops a later wave",
    AddEnd: "the wave review adds a wave at the end",
    Insert: "the wave review inserts a wave",
  })[action] ?? null;
