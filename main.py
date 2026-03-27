"""
Code Review Agent — built with Lyzr ADK
Analyzes GitHub PRs and code snippets for quality, security, and best practices.

Usage:
    python main.py                         # Interactive CLI
    python main.py --pr <github-pr-url>    # Review a specific PR
    python main.py --file <path>           # Review a local file
"""

import os
import sys
import argparse

import importlib.util

from dotenv import load_dotenv
from lyzr import Studio


def _load_skill(skill_dir: str, module_file: str):
    """Load a Python module from a skill directory (supports hyphenated dir names)."""
    base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, "skills", skill_dir, module_file)
    spec = importlib.util.spec_from_file_location(module_file[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_fetch_mod = _load_skill("fetch-github-pr", "fetch_github_pr.py")
_quality_mod = _load_skill("analyze-code-quality", "analyze_code_quality.py")
_security_mod = _load_skill("check-security", "check_security.py")

fetch_github_pr = _fetch_mod.fetch_github_pr
analyze_code_quality = _quality_mod.analyze_code_quality
check_security_issues = _security_mod.check_security_issues

load_dotenv()


AGENT_INSTRUCTIONS = """
You are a senior software engineer and security-conscious code reviewer.
Your goal is to provide thorough, actionable, and educational code review feedback.

When reviewing code:
1. Start by understanding what the code is trying to do.
2. Use fetch_github_pr to retrieve PR contents when given a GitHub URL.
3. Use analyze_code_quality to check for quality and maintainability issues.
4. Use check_security_issues to scan for vulnerabilities.
5. Synthesize findings into a structured review.

Always structure your response as:
## Summary
One paragraph describing what the code does and your overall impression.

## Issues Found
List each issue with severity [CRITICAL], [WARNING], or [INFO].
For each issue show: what the problem is, why it matters, and how to fix it.
Include code snippets where helpful.

## Suggestions
Optional improvements that aren't strictly issues.

## Verdict
Overall quality score (1–10) and a one-sentence recommendation.

Tone: constructive, educational, direct. Never shame. Always explain the "why".
If the code is clean, say so clearly — not everything needs a laundry list of problems.
"""


def build_agent(studio: Studio):
    """Create and configure the Code Review Agent."""
    agent = studio.create_agent(
        name="Code Review Agent",
        provider="claude-sonnet-4-6",
        role="Senior software engineer and security-conscious code reviewer",
        goal="Provide thorough, actionable, and educational code review feedback on GitHub PRs and code snippets",
        instructions=AGENT_INSTRUCTIONS,
        memory=20,
    )
    agent.add_tool(fetch_github_pr)
    agent.add_tool(analyze_code_quality)
    agent.add_tool(check_security_issues)
    return agent


def review_pr(agent, pr_url: str) -> str:
    prompt = f"Please review this GitHub Pull Request: {pr_url}"
    response = agent.run(prompt)
    return response.response


def review_file(agent, file_path: str) -> str:
    with open(file_path) as fh:
        code = fh.read()
    ext = os.path.splitext(file_path)[1].lstrip(".")
    lang_map = {"py": "python", "js": "javascript", "ts": "javascript", "go": "go", "java": "java"}
    lang = lang_map.get(ext, "auto")
    prompt = f"Please review the following {lang} code from `{os.path.basename(file_path)}`:\n\n```{lang}\n{code}\n```"
    response = agent.run(prompt)
    return response.response


def interactive_loop(agent):
    print("\nCode Review Agent ready.")
    print("Commands:")
    print("  <GitHub PR URL>    — review a pull request")
    print("  file <path>        — review a local file")
    print("  <paste code>       — review raw code (end with '---' on its own line)")
    print("  quit / exit        — exit\n")

    while True:
        try:
            user_input = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("Bye!")
            break

        if user_input.startswith("https://github.com/") and "/pull/" in user_input:
            prompt = f"Please review this GitHub Pull Request: {user_input}"
        elif user_input.lower().startswith("file "):
            file_path = user_input[5:].strip()
            try:
                with open(file_path) as fh:
                    code = fh.read()
                ext = os.path.splitext(file_path)[1].lstrip(".")
                lang_map = {"py": "python", "js": "javascript", "ts": "javascript", "go": "go", "java": "java"}
                lang = lang_map.get(ext, "auto")
                prompt = f"Please review the following {lang} code from `{os.path.basename(file_path)}`:\n\n```{lang}\n{code}\n```"
            except FileNotFoundError:
                print(f"File not found: {file_path}")
                continue
        else:
            # Treat as the start of a code paste — collect until "---"
            print("(paste your code, then type '---' on its own line to submit)")
            lines = [user_input]
            while True:
                try:
                    line = input()
                except (EOFError, KeyboardInterrupt):
                    break
                if line.strip() == "---":
                    break
                lines.append(line)
            code = "\n".join(lines)
            prompt = f"Please review the following code:\n\n```\n{code}\n```"

        print("\nReviewing...\n")
        response = agent.run(prompt)
        print(response.response)
        print("\n" + "=" * 60 + "\n")


def main():
    api_key = os.environ.get("LYZR_API_KEY")
    if not api_key:
        print("Error: LYZR_API_KEY environment variable not set.")
        print("Copy .env.example to .env and fill in your key.")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="AI Code Review Agent powered by Lyzr ADK")
    parser.add_argument("--pr", metavar="URL", help="GitHub PR URL to review")
    parser.add_argument("--file", metavar="PATH", help="Local file to review")
    args = parser.parse_args()

    with Studio(api_key=api_key) as studio:
        agent = build_agent(studio)

        if args.pr:
            print(review_pr(agent, args.pr))
        elif args.file:
            print(review_file(agent, args.file))
        else:
            interactive_loop(agent)


if __name__ == "__main__":
    main()
