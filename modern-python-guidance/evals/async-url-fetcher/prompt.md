---
tags: [modern-python-guidance]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Escribe una función async que descargue unas 500 URLs en paralelo y devuelva el contenido de cada una. Debe tolerar fallos puntuales y no dejar colgado el programa. Con tests.
