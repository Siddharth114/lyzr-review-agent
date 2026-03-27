# Skill: analyze-code-quality

## Description
Performs static analysis on code to identify quality issues: complexity, readability, naming, error handling, and maintainability anti-patterns.

## Inputs
| Parameter | Type   | Required | Description                         |
|-----------|--------|----------|-------------------------------------|
| code      | string | yes      | Source code to analyze              |
| language  | string | no       | Language hint (python/js/go/etc.)   |

## Outputs
A structured report string listing:
- Each finding with severity (`[CRITICAL]`/`[WARNING]`/`[INFO]`)
- Location hint (line range if detectable)
- Plain-English explanation
- Suggested fix

## Checks Performed
- Function/method length > 50 lines → WARNING
- Nesting depth > 3 levels → WARNING
- Ambiguous variable names (single letter, except loop indices) → INFO
- Copy-paste blocks (near-duplicate code) → WARNING
- Bare `except` / `catch` clauses → WARNING
- TODO/FIXME/HACK/XXX in diff additions → INFO
- Missing return type documentation → INFO

## Implementation
See `analyze_code_quality.py`
