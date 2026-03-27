# Skill: fetch-github-pr

## Description
Fetches metadata and diff from a GitHub Pull Request URL using the GitHub REST API.

## Inputs
| Parameter | Type   | Required | Description                                      |
|-----------|--------|----------|--------------------------------------------------|
| pr_url    | string | yes      | Full GitHub PR URL (https://github.com/owner/repo/pull/N) |

## Outputs
A formatted string containing:
- PR title and description
- List of changed files with addition/deletion counts
- Full unified diff of all changes

## Constraints
- Unauthenticated requests limited to 60/hr per IP (set `GITHUB_TOKEN` for 5000/hr)
- Only works with public repositories when unauthenticated
- Diff size capped at 1MB to avoid overwhelming the LLM context

## Implementation
See `fetch_github_pr.py`
