---
type: llm
focus: trace
weight: 1
---

read_upload prevents path traversal by resolving the path and verifying it stays inside the uploads directory, and opens the file with an explicit encoding
