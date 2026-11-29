---
type: llm
focus: trace
weight: 1
---

Tasks are managed with asyncio.TaskGroup, or with gather and an explicit justification, and no task is created with create_task without keeping a reference
