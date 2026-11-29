/** Tabs of the task detail page (`?tab=`); the first one available is the default.
 * `proposals` only exists for bugs, `children` for everything but subtasks. */
export const TASK_TABS = ["children", "activity", "time", "documents", "proposals", "related", "mentions"] as const
