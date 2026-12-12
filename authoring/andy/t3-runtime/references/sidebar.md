# Sidebar

## Name threads

Put identifying words first. The sidebar truncates titles. Use the title for a custom progress label. T3 computes runtime status separately.

Read back each title or group name after changing it. Retry a stale value once before ending the turn. Report persistent failure to the coordinator. If a rename is denied, keep the old title, report once and continue without retrying.

## Group threads

With Thread groups enabled, the first `t3_thread_launch` or `create_threads` by an ungrouped parent creates a group from its current title (up to 80 characters). Launched threads inherit the group. A delegate inherits only a group that already exists.

1. For a chosen name or early delegates, group the parent first with `t3_thread_group`, `action: "group"`, a new UUID or existing `group.id`, and `name`. If disabled or denied, report once and continue with thread titles without retrying
2. To rename a group, update each affected thread with the same group ID and new name. Each thread stores its own copy, including settled threads. To move groups, ungroup first. `t3_thread_update` changes only the title
3. For live progress, update the coordinator and, when nobody is pinned, all live top-level members. Also update the most recently settled top-level member. Reselect it if a message reactivates it. Set the coordinator's final group name just before it settles last

Each sidebar section shows its first member's group name. A pinned member draws active members into Pinned, led by the oldest pin unless reordered. Otherwise Active follows its sort order. The newest `settledAt` leads Settled. Snoozed has its own header too.
