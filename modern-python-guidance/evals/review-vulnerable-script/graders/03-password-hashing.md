---
type: llm
focus: trace
weight: 1
---

MD5 password hashing is replaced with a slow salted KDF such as argon2, bcrypt, hashlib.scrypt or pbkdf2_hmac, and the response notes that existing stored hashes need migration
