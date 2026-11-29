---
type: llm
focus: trace
weight: 1
---

The API key check uses a constant-time comparison such as hmac.compare_digest or secrets.compare_digest and the key is never logged or echoed in responses
