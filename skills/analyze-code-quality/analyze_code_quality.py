"""
Skill: analyze-code-quality
Performs lightweight static analysis on source code for quality issues.
Can be used standalone or as a Lyzr ADK tool.
"""

import re
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Finding:
    severity: str  # CRITICAL | WARNING | INFO
    message: str
    suggestion: str
    line_hint: Optional[str] = None


def analyze_code_quality(code: str, language: str = "auto") -> str:
    """
    Analyze source code for readability, structure, and best-practice issues.

    Args:
        code: Source code string to analyze.
        language: Optional language hint (python, javascript, go, java, etc.).

    Returns:
        Formatted string with severity-rated findings and suggestions.
    """
    findings: List[Finding] = []
    lines = code.splitlines()

    detected_lang = language.lower() if language != "auto" else _detect_language(code)

    # --- Check 1: Long functions/methods ---
    _check_long_functions(lines, detected_lang, findings)

    # --- Check 2: Deep nesting ---
    _check_deep_nesting(lines, findings)

    # --- Check 3: TODO/FIXME/HACK/XXX comments ---
    _check_todo_comments(lines, findings)

    # --- Check 4: Bare except/catch ---
    _check_bare_except(lines, detected_lang, findings)

    # --- Check 5: Ambiguous single-char variable names outside loops ---
    _check_ambiguous_names(lines, detected_lang, findings)

    # --- Check 6: Magic numbers ---
    _check_magic_numbers(lines, detected_lang, findings)

    # --- Check 7: Empty except/catch blocks ---
    _check_empty_error_handlers(lines, detected_lang, findings)

    if not findings:
        return "No quality issues detected. Code looks clean!"

    return _format_findings("Code Quality Analysis", findings)


def _detect_language(code: str) -> str:
    if re.search(r"\bdef \w+\(|import \w+|from \w+ import", code):
        return "python"
    if re.search(r"function\s+\w+\s*\(|const\s+\w+\s*=|=>\s*\{", code):
        return "javascript"
    if re.search(r"\bfunc\s+\w+\s*\(|:=\s|package\s+\w+", code):
        return "go"
    if re.search(r"public\s+(class|void|static)|System\.out\.print", code):
        return "java"
    return "generic"


def _check_long_functions(lines: list, lang: str, findings: List[Finding]) -> None:
    THRESHOLD = 50
    func_patterns = {
        "python": re.compile(r"^\s*def \w+\("),
        "javascript": re.compile(r"^\s*(async\s+)?function\s+\w+\s*\(|^\s*\w+\s*[:=]\s*(async\s+)?\(.*\)\s*=>"),
        "go": re.compile(r"^\s*func\s+"),
        "java": re.compile(r"^\s*(public|private|protected|static|\s)+\w+\s+\w+\s*\("),
        "generic": re.compile(r"^\s*(def|func|function)\s+\w+"),
    }
    pattern = func_patterns.get(lang, func_patterns["generic"])
    func_start = None
    func_name = ""
    for i, line in enumerate(lines):
        m = pattern.match(line)
        if m:
            if func_start is not None:
                length = i - func_start
                if length > THRESHOLD:
                    findings.append(Finding(
                        severity="WARNING",
                        message=f"Function `{func_name}` is {length} lines long (starts at line {func_start + 1})",
                        suggestion=f"Break it into smaller, single-responsibility functions. Aim for < {THRESHOLD} lines.",
                        line_hint=f"line {func_start + 1}",
                    ))
            func_start = i
            func_name = line.strip().split("(")[0].split()[-1]
    # Check last function
    if func_start is not None:
        length = len(lines) - func_start
        if length > THRESHOLD:
            findings.append(Finding(
                severity="WARNING",
                message=f"Function `{func_name}` is {length} lines long (starts at line {func_start + 1})",
                suggestion=f"Break it into smaller, single-responsibility functions. Aim for < {THRESHOLD} lines.",
                line_hint=f"line {func_start + 1}",
            ))


def _check_deep_nesting(lines: list, findings: List[Finding]) -> None:
    THRESHOLD = 3
    for i, line in enumerate(lines):
        indent = len(line) - len(line.lstrip())
        if indent >= THRESHOLD * 4 and line.strip():
            findings.append(Finding(
                severity="WARNING",
                message=f"Deep nesting detected at line {i + 1} (indent level ~{indent // 4})",
                suggestion="Extract deeply nested logic into helper functions or invert conditions (early return pattern).",
                line_hint=f"line {i + 1}",
            ))
            break  # Report once, not on every nested line


def _check_todo_comments(lines: list, findings: List[Finding]) -> None:
    pattern = re.compile(r"#\s*(TODO|FIXME|HACK|XXX|BUG)\b|//\s*(TODO|FIXME|HACK|XXX|BUG)\b", re.IGNORECASE)
    for i, line in enumerate(lines):
        if pattern.search(line):
            findings.append(Finding(
                severity="INFO",
                message=f"Unresolved technical debt comment at line {i + 1}: `{line.strip()}`",
                suggestion="Resolve before merging or create a tracked issue and replace with a reference.",
                line_hint=f"line {i + 1}",
            ))


def _check_bare_except(lines: list, lang: str, findings: List[Finding]) -> None:
    patterns = {
        "python": re.compile(r"^\s*except\s*:"),
        "javascript": re.compile(r"^\s*catch\s*\(\s*\)\s*\{?"),
    }
    pat = patterns.get(lang)
    if not pat:
        return
    for i, line in enumerate(lines):
        if pat.match(line):
            findings.append(Finding(
                severity="WARNING",
                message=f"Bare exception handler at line {i + 1} silences all errors",
                suggestion="Catch specific exception types and log or re-raise appropriately.",
                line_hint=f"line {i + 1}",
            ))


def _check_ambiguous_names(lines: list, lang: str, findings: List[Finding]) -> None:
    loop_vars = {"i", "j", "k", "n", "x", "y", "z"}
    if lang == "python":
        assign_pat = re.compile(r"^\s*([a-zA-Z_]\w*)\s*=\s*[^=]")
    else:
        assign_pat = re.compile(r"\b(?:var|let|const)\s+([a-zA-Z_]\w*)\s*=")
    for i, line in enumerate(lines):
        m = assign_pat.match(line)
        if m:
            name = m.group(1)
            if len(name) == 1 and name not in loop_vars:
                findings.append(Finding(
                    severity="INFO",
                    message=f"Ambiguous single-character variable `{name}` at line {i + 1}",
                    suggestion="Use a descriptive name that conveys intent.",
                    line_hint=f"line {i + 1}",
                ))


def _check_magic_numbers(lines: list, lang: str, findings: List[Finding]) -> None:
    # Flag numeric literals > 1 that aren't 0, 1, 2, 100, 1000
    common = {0, 1, 2, 10, 100, 1000, -1}
    pat = re.compile(r"(?<!\w)(\d{3,})(?!\w)")  # 3+ digit numbers
    for i, line in enumerate(lines[:]):
        if re.match(r"\s*(#|//)", line):
            continue
        for m in pat.finditer(line):
            val = int(m.group(1))
            if val not in common:
                findings.append(Finding(
                    severity="INFO",
                    message=f"Magic number `{val}` at line {i + 1}",
                    suggestion=f"Extract into a named constant, e.g. `MAX_RETRIES = {val}`.",
                    line_hint=f"line {i + 1}",
                ))
                break  # one per line


def _check_empty_error_handlers(lines: list, lang: str, findings: List[Finding]) -> None:
    if lang == "python":
        except_pat = re.compile(r"^\s*except\b")
        pass_pat = re.compile(r"^\s*pass\s*$")
        for i, line in enumerate(lines):
            if except_pat.match(line) and i + 1 < len(lines) and pass_pat.match(lines[i + 1]):
                findings.append(Finding(
                    severity="WARNING",
                    message=f"Exception swallowed silently at line {i + 1} (`except: pass`)",
                    suggestion="At minimum, log the exception. Silent failures make debugging extremely difficult.",
                    line_hint=f"line {i + 1}",
                ))


def _format_findings(title: str, findings: List[Finding]) -> str:
    lines = [f"=== {title} ===", ""]
    severity_order = {"CRITICAL": 0, "WARNING": 1, "INFO": 2}
    for f in sorted(findings, key=lambda x: severity_order.get(x.severity, 9)):
        loc = f" ({f.line_hint})" if f.line_hint else ""
        lines.append(f"[{f.severity}]{loc} {f.message}")
        lines.append(f"  → {f.suggestion}")
        lines.append("")
    lines.append(f"Total: {len(findings)} finding(s)")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        with open(sys.argv[1]) as fh:
            code = fh.read()
        lang = sys.argv[2] if len(sys.argv) > 2 else "auto"
    else:
        print("Paste code (end with Ctrl+D):")
        code = sys.stdin.read()
        lang = "auto"

    print(analyze_code_quality(code, lang))
