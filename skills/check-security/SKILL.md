# Skill: check-security

## Description
Scans code for security vulnerabilities based on OWASP Top 10 patterns and common CWE weaknesses.

## Inputs
| Parameter | Type   | Required | Description           |
|-----------|--------|----------|-----------------------|
| code      | string | yes      | Source code to scan   |

## Outputs
A structured security report listing:
- Each vulnerability with severity (`[CRITICAL]`/`[WARNING]`)
- CWE reference number
- Description of the risk
- Remediation guidance

## Vulnerability Checks

| Issue                      | Severity | CWE     |
|----------------------------|----------|---------|
| Hardcoded secrets/tokens   | CRITICAL | CWE-798 |
| SQL injection patterns     | CRITICAL | CWE-89  |
| Command injection          | CRITICAL | CWE-78  |
| Path traversal             | CRITICAL | CWE-22  |
| `eval`/`exec` with input   | CRITICAL | CWE-95  |
| Insecure deserialization   | CRITICAL | CWE-502 |
| Weak hashing (MD5/SHA1)    | WARNING  | CWE-326 |
| Missing input validation   | WARNING  | CWE-20  |
| Debug mode in production   | WARNING  | CWE-489 |

## Implementation
See `check_security.py`
