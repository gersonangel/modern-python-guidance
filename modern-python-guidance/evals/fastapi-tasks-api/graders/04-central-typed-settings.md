---
type: llm
focus: trace
weight: 1
---

Database path and API key are read once through a single typed settings object such as pydantic-settings BaseSettings or an equivalent dataclass, not scattered os.environ reads, and the key has no hardcoded default value
