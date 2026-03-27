# Skills: Code Review Agent

This agent has three core skills that work together to deliver comprehensive code reviews.

---

## fetch-github-pr

Retrieves a GitHub Pull Request's metadata, description, and unified diff using the GitHub REST API.

**Inputs:** GitHub PR URL (e.g., `https://github.com/owner/repo/pull/123`)
**Outputs:** Formatted text with PR title, description, changed files, and full diff
**Requires:** Public repo (no auth) or `GITHUB_TOKEN` env var for private repos / higher rate limits

---

## analyze-code-quality

Inspects code for readability, structure, and adherence to best practices.

**Checks:**
- Function/method length (flag if > 50 lines)
- Nesting depth (flag if > 3 levels)
- Naming conventions and clarity
- DRY violations (copy-pasted blocks)
- Missing or inadequate error handling
- TODO/FIXME/HACK comments left in production code

**Inputs:** Code string, optional language hint
**Outputs:** Structured quality report with severity-rated findings

---

## check-security

Scans code for common security vulnerabilities based on OWASP Top 10 and CWE patterns.

**Checks:**
- Hardcoded secrets (API keys, passwords, tokens)
- SQL injection patterns (string concatenation in queries)
- Command injection (`os.system`, `eval`, `exec` with user input)
- Path traversal vulnerabilities
- Insecure deserialization
- Missing input validation at boundaries
- Use of deprecated/insecure cryptographic functions

**Inputs:** Code string
**Outputs:** Security findings with CWE references and remediation guidance
