# Code Review Guidelines

This document seeds the agent's knowledge base with principles, patterns, and anti-patterns for effective code review.

---

## Core Principles

### 1. Single Responsibility Principle (SRP)
Every function, class, or module should do one thing and do it well. If you can't describe what a function does without using the word "and", it's doing too much.

### 2. Don't Repeat Yourself (DRY)
Duplicated code is a maintenance liability. When logic is copied, bugs get fixed in one place but not the other. Extract shared logic into reusable functions.

### 3. Fail Fast
Validate inputs at the entry point. Return or throw early rather than letting invalid state propagate deep into the system where the error becomes harder to diagnose.

### 4. Explicit over Implicit
Code should state its intent clearly. Avoid "magic" behavior that depends on hidden state, surprising defaults, or obscure language features.

### 5. Defensive Programming
Assume inputs can be wrong, external services can fail, and edge cases will be hit in production. Handle them explicitly.

---

## Security Essentials (OWASP Top 10)

### A01 — Broken Access Control
- Always verify authorization server-side, never rely on client-provided roles
- Apply principle of least privilege
- Log and alert on access control failures

### A02 — Cryptographic Failures
- Never use MD5 or SHA-1 for security purposes
- Use bcrypt/scrypt/Argon2 for password hashing — never plain SHA
- Encrypt sensitive data at rest and in transit (TLS 1.2+)

### A03 — Injection (SQL, Command, Code)
- Use parameterized queries — never concatenate user input into SQL
- Never call `os.system()` or `shell=True` with user input
- Never use `eval()` or `exec()` on dynamic strings

### A04 — Insecure Design
- Threat model new features — ask "what can go wrong?"
- Rate-limit sensitive endpoints
- Don't expose stack traces or internal errors to end users

### A05 — Security Misconfiguration
- Debug mode must be off in production
- Remove default credentials, unused endpoints, and example files
- Set appropriate HTTP security headers

### A06 — Vulnerable Components
- Don't pin to old library versions with known CVEs
- Run `pip audit` / `npm audit` / `govulncheck` in CI
- Prefer minimal dependencies

### A07 — Authentication Failures
- Implement account lockout after N failed attempts
- Use secure, random session tokens
- Enforce MFA for privileged accounts

### A08 — Software and Data Integrity Failures
- Never deserialize data from untrusted sources with `pickle`, `yaml.load` (unsafe loader), or `marshal`
- Verify checksums of downloaded artifacts in CI pipelines

### A09 — Security Logging and Monitoring Failures
- Log authentication events, access control failures, and input validation errors
- Never log passwords, tokens, or PII

### A10 — Server-Side Request Forgery (SSRF)
- Validate and allowlist URLs before fetching them server-side
- Block requests to internal network ranges (169.254.x.x, 10.x.x.x, etc.)

---

## Common Code Quality Anti-Patterns

### God Function
A function that is hundreds of lines long, mixes concerns, and is called from everywhere. Extract sub-functions with clear names.

### Boolean Flag Parameters
`process(data, True, False, True)` — unreadable. Use named parameters, enums, or separate functions.

### Magic Numbers
`if retries > 3` — what is 3? `if retries > MAX_RETRIES` is self-documenting.

### Deep Nesting (Arrow Code)
Three or more levels of `if`/`for` nesting. Use early returns, guard clauses, or extract functions.

### Swallowed Exceptions
`except: pass` or `catch (e) {}` — silent failures are the hardest bugs to diagnose. Always log at minimum.

### Mutable Default Arguments (Python)
`def foo(x, data=[])` — the list is shared across all calls. Use `data=None` and initialize inside.

### `not in` checks before collection operations
Check membership before deletion/access rather than catching KeyError/IndexError.

---

## Review Severity Guide

| Severity | When to Use | Example |
|----------|-------------|---------|
| CRITICAL | Security vulnerability, data loss risk, correctness bug | SQL injection, hardcoded credentials |
| WARNING  | Likely future bug, significant maintainability problem | Swallowed exception, 200-line function |
| INFO     | Style, readability, minor improvement | Magic number, missing docstring |

Block a PR merge on CRITICAL issues. WARNING issues should be addressed but may be merged with a follow-up ticket. INFO issues are suggestions.
