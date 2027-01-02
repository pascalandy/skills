# Output template

Keep every heading. For an empty section or line, write `none`. Replace the two example module rows.

```markdown
## Architecture

### Overview
- Deployment: <deployment choice> on <platform>
- Language and framework: <language>, <framework>
- Deployment decision: <link to the decision>

### Modules
| Module | Type | Responsibility | Owns data | Level and decision | Public API | Events |
|---|---|---|---|---|---|---|
| billing | core | Plans, subscriptions, invoices | subscriptions, invoices | 3 ([decision](<path>)) | `subscribe()`, `cancel()` | none |
| settings | supporting | User preferences | preferences | 0 ([decision](<path>)) | `getSettings()`, `updateSettings()` | none |

### Building blocks
<filled rows from references/building-blocks.md>

### Ports
- Port: <port>, implemented by <adapter>. Decision: <link to the decision>
- Direct call: <service>

### Communication
- Calls: module public APIs only
- Events: <event>, emitted by <module>, consumed by <module>
- Queued jobs: <job>, run by <queue>

### Folder tree
<tree from Step 8>

### Guardrails
- Boundary mechanism: <tool and rules>
- Boundary decisions: <links to the decisions>

### Evolution triggers
- When <trigger>, raise <module> to level <n>
- When <Step 5 condition>, add a port for <service>
- When <trigger>, extract <module> into a service

### Open questions and risks
1. <question>. Owner or spike: <name>
```
