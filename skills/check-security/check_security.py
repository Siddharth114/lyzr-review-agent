"""
Skill: check-security
Scans source code for security vulnerabilities based on OWASP Top 10 and CWE patterns.
Can be used standalone or as a Lyzr ADK tool.
"""

import re
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class SecurityFinding:
    severity: str       # CRITICAL | WARNING
    cwe: str            # e.g. CWE-89
    title: str
    description: str
    remediation: str
    line_hint: str = ""


# Each rule: (severity, CWE, title, description, remediation, [pattern])
_RULES: List[Tuple] = [
    (
        "CRITICAL", "CWE-798",
        "Hardcoded Secret Detected",
        "A secret, token, password, or API key appears to be hardcoded in the source.",
        "Store secrets in environment variables or a secrets manager (e.g. AWS Secrets Manager, HashiCorp Vault). Never commit credentials.",
        re.compile(
            r'(?i)(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key)\s*=\s*["\'][^"\']{6,}["\']',
            re.IGNORECASE,
        ),
    ),
    (
        "CRITICAL", "CWE-89",
        "Potential SQL Injection",
        "User input appears to be concatenated directly into a SQL query string.",
        "Use parameterized queries or an ORM. Never build SQL strings from user input.",
        re.compile(
            r'(?i)(execute|query|cursor\.execute)\s*\(\s*[f"\'](.*)(SELECT|INSERT|UPDATE|DELETE|DROP)',
            re.IGNORECASE,
        ),
    ),
    (
        "CRITICAL", "CWE-89",
        "Potential SQL Injection (string format)",
        "A SQL-like string is being constructed with % or .format() substitution.",
        "Use parameterized queries or prepared statements.",
        re.compile(
            r'(?i)(SELECT|INSERT|UPDATE|DELETE|DROP).{0,80}(%s|%d|\{.*\})',
            re.IGNORECASE,
        ),
    ),
    (
        "CRITICAL", "CWE-78",
        "Command Injection Risk",
        "`os.system`, `subprocess` with `shell=True`, or similar is called with a variable argument.",
        "Use `subprocess.run` with a list of arguments (not a string) and `shell=False`. Validate/sanitize all external input.",
        re.compile(
            r'os\.system\s*\(|subprocess\.(call|run|Popen)\s*\([^)]*shell\s*=\s*True',
            re.IGNORECASE,
        ),
    ),
    (
        "CRITICAL", "CWE-95",
        "Use of `eval` or `exec` with Dynamic Input",
        "`eval()` or `exec()` executed on a variable or user-controlled string is a code injection vector.",
        "Avoid `eval`/`exec` entirely. If you need dynamic behavior, use a safe parser or a whitelist approach.",
        re.compile(r'\beval\s*\(|\bexec\s*\('),
    ),
    (
        "CRITICAL", "CWE-22",
        "Path Traversal Risk",
        "A file path is constructed using user input, which may allow `../` traversal to access arbitrary files.",
        "Resolve and validate paths with `os.path.realpath` and assert the resolved path starts with the intended base directory.",
        re.compile(
            r'open\s*\([^)]*\+|os\.path\.(join|abspath)\s*\([^)]*request|flask\.request',
            re.IGNORECASE,
        ),
    ),
    (
        "CRITICAL", "CWE-502",
        "Insecure Deserialization",
        "`pickle.loads`, `yaml.load` (without Loader), or `marshal.loads` can execute arbitrary code.",
        "Use `pickle` only with trusted data. Use `yaml.safe_load` instead of `yaml.load`. Prefer JSON for untrusted input.",
        re.compile(r'pickle\.(loads?|Unpickler)|yaml\.load\s*\([^)]*\)(?!.*Loader)|marshal\.loads?'),
    ),
    (
        "WARNING", "CWE-326",
        "Weak Cryptographic Hash",
        "MD5 or SHA-1 are cryptographically broken and should not be used for security purposes.",
        "Use SHA-256 or stronger. For passwords, use bcrypt, scrypt, or Argon2.",
        re.compile(r'\bhashlib\.(md5|sha1)\b|MD5\s*\(|SHA1\s*\(', re.IGNORECASE),
    ),
    (
        "WARNING", "CWE-489",
        "Debug Mode Enabled in Code",
        "`DEBUG=True` or `debug=True` left in production code can expose stack traces and sensitive info.",
        "Use environment variables to control debug mode. Ensure it is `False` in production.",
        re.compile(r'\bDEBUG\s*=\s*True\b|\bdebug\s*=\s*True\b'),
    ),
    (
        "WARNING", "CWE-20",
        "Missing Input Validation at Boundary",
        "Data from `request`, `input()`, `argv`, or `os.environ` is used without apparent validation or sanitization.",
        "Validate type, length, format, and range of all external inputs before use.",
        re.compile(
            r'\brequest\.(args|form|json|data|get)\b|input\s*\(|sys\.argv|os\.environ\.get',
            re.IGNORECASE,
        ),
    ),
]


def check_security_issues(code: str) -> str:
    """
    Scan source code for common security vulnerabilities.

    Args:
        code: Source code string to scan.

    Returns:
        Formatted security report with CWE references and remediation guidance.
        Returns a clean message if no issues are found.
    """
    findings: List[SecurityFinding] = []
    lines = code.splitlines()

    for severity, cwe, title, description, remediation, pattern in _RULES:
        matched_lines = []
        for i, line in enumerate(lines):
            # Skip comment lines
            stripped = line.strip()
            if stripped.startswith("#") or stripped.startswith("//") or stripped.startswith("*"):
                continue
            if pattern.search(line):
                matched_lines.append(i + 1)

        if matched_lines:
            line_refs = ", ".join(f"line {n}" for n in matched_lines[:5])
            if len(matched_lines) > 5:
                line_refs += f" (+{len(matched_lines) - 5} more)"
            findings.append(SecurityFinding(
                severity=severity,
                cwe=cwe,
                title=title,
                description=description,
                remediation=remediation,
                line_hint=line_refs,
            ))

    if not findings:
        return "No security vulnerabilities detected by pattern analysis.\nNote: This is a pattern-based scan. A full security audit requires manual review and dedicated SAST tooling."

    return _format_security_report(findings)


def _format_security_report(findings: List[SecurityFinding]) -> str:
    severity_order = {"CRITICAL": 0, "WARNING": 1}
    sorted_findings = sorted(findings, key=lambda f: severity_order.get(f.severity, 9))

    sections = ["=== Security Analysis ===", ""]
    criticals = sum(1 for f in findings if f.severity == "CRITICAL")
    warnings = sum(1 for f in findings if f.severity == "WARNING")
    sections.append(f"Found {criticals} CRITICAL and {warnings} WARNING issue(s).\n")

    for f in sorted_findings:
        sections.append(f"[{f.severity}] {f.title}  ({f.cwe})")
        if f.line_hint:
            sections.append(f"  Location: {f.line_hint}")
        sections.append(f"  Risk:     {f.description}")
        sections.append(f"  Fix:      {f.remediation}")
        sections.append("")

    sections.append("Note: This is a pattern-based scan. Always perform manual review for security-critical code.")
    return "\n".join(sections)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        with open(sys.argv[1]) as fh:
            code = fh.read()
    else:
        print("Paste code (end with Ctrl+D):")
        code = sys.stdin.read()

    print(check_security_issues(code))
