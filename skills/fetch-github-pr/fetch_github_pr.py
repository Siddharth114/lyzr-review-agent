"""
Skill: fetch-github-pr
Fetches PR metadata and diff from the GitHub REST API.
Can be used standalone or as a Lyzr ADK tool.
"""

import os
import re
import requests


def fetch_github_pr(pr_url: str) -> str:
    """
    Fetch metadata and unified diff from a GitHub Pull Request URL.

    Args:
        pr_url: Full GitHub PR URL, e.g. https://github.com/owner/repo/pull/123

    Returns:
        Formatted string with PR title, description, changed files, and diff.
        Returns an error message string if the request fails.
    """
    match = re.match(
        r"https://github\.com/([^/]+)/([^/]+)/pull/(\d+)", pr_url.strip()
    )
    if not match:
        return f"Error: Could not parse GitHub PR URL: {pr_url!r}. Expected format: https://github.com/owner/repo/pull/123"

    owner, repo, pr_number = match.group(1), match.group(2), match.group(3)

    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    base = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"

    # Fetch PR metadata
    pr_resp = requests.get(base, headers=headers, timeout=15)
    if pr_resp.status_code == 404:
        return f"Error: PR not found — {pr_url}. Ensure the repo is public or GITHUB_TOKEN has access."
    if pr_resp.status_code == 403:
        return "Error: GitHub API rate limit exceeded. Set GITHUB_TOKEN env var to increase the limit."
    if not pr_resp.ok:
        return f"Error: GitHub API returned {pr_resp.status_code} for {pr_url}"

    pr = pr_resp.json()

    # Fetch changed files
    files_resp = requests.get(f"{base}/files", headers=headers, timeout=15)
    files_data = files_resp.json() if files_resp.ok else []

    # Fetch diff
    diff_headers = {**headers, "Accept": "application/vnd.github.diff"}
    diff_resp = requests.get(base, headers=diff_headers, timeout=30)
    diff_text = diff_resp.text if diff_resp.ok else "(diff unavailable)"

    # Cap diff size to avoid blowing the LLM context window
    MAX_DIFF_CHARS = 12_000
    if len(diff_text) > MAX_DIFF_CHARS:
        diff_text = diff_text[:MAX_DIFF_CHARS] + f"\n\n... (diff truncated at {MAX_DIFF_CHARS} chars)"

    # Build summary of changed files
    files_summary = ""
    for f in files_data[:30]:  # cap at 30 files
        status = f.get("status", "modified")
        additions = f.get("additions", 0)
        deletions = f.get("deletions", 0)
        files_summary += f"  [{status}] {f['filename']}  +{additions}/-{deletions}\n"

    body = pr.get("body") or "(no description provided)"

    output = f"""=== GitHub Pull Request ===
Title:    {pr['title']}
Author:   {pr['user']['login']}
State:    {pr['state']}
Base:     {pr['base']['ref']}  ←  Head: {pr['head']['ref']}
URL:      {pr_url}
Commits:  {pr.get('commits', '?')}
Changes:  +{pr.get('additions', '?')} / -{pr.get('deletions', '?')} across {pr.get('changed_files', '?')} files

=== Description ===
{body}

=== Changed Files ===
{files_summary.strip() or "(none listed)"}

=== Diff ===
{diff_text}
"""
    return output


if __name__ == "__main__":
    import sys

    url = sys.argv[1] if len(sys.argv) > 1 else input("GitHub PR URL: ").strip()
    print(fetch_github_pr(url))
