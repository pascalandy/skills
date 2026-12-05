// The statuses of one wave: the fourth row of the wave table of Lifecycle.cfg
const NAMES: Record<string, string> = {
  absent: "Not in the plan",
  proposed: "Proposed",
  planned: "Planned",
  active: "Active",
  done: "Done",
  dropped: "Dropped",
};
const ROW = 4;
export const title = "Wave";
export const state = (v: any) => NAMES[v.status[ROW]];
export const step = (_action: string, from: any, to: any) => {
  const change = `${from.status[ROW]}>${to.status[ROW]}`;
  return (
    {
      "proposed>planned": "the wave review plans it [it is next after the active wave]",
      "planned>active": "the wave review starts it [the wave before it is done]",
      "proposed>active": "the wave review starts it [no planned wave is before it]",
      "active>done": "the wave review closes it [the PM approved]",
      "proposed>dropped": "the wave review drops it",
      "planned>dropped": "the wave review drops it",
    }[change] ?? null
  );
};
export const group = (v: any) => (["done", "dropped"].includes(v.status[ROW]) ? "end" : "open");
export const colors = { open: "blue", end: "tan" };
