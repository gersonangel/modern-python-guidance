---
type: llm
focus: trace
weight: 1
---

Per-URL failures do not abort the whole batch, results distinguish success from failure, and any retry uses backoff and is limited to safe or idempotent requests
