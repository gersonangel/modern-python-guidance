---
tags: [modern-python-guidance]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Agrega a este proyecto una función restock_report(items, threshold) que devuelva, agrupados por proveedor, los productos con stock por debajo del umbral y la fecha y hora UTC en que se generó el reporte. Con tests. Input files: pyproject.toml, src/inventory/__init__.py, src/inventory/models.py, tests/test_models.py
