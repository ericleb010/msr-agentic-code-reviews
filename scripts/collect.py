from dotenv import load_dotenv
from github import Github, Auth
import os
import time
from typing import Any

def find_agent_pull_requests(client: Github, agent_app_name: str, page_start: int = 0):
    stats = {
        "total": 0,
        "not_user": 0,
        "no_comments": 0,
    }

    start = time.time()
    print(f"Searching for {agent_app_name} at page {page_start}")

    qualifiers: Any = {
        "is": "pr",
        "reviewed-by": f"app/{agent_app_name}",
        "state": "closed",
    }

    if page_start != 0:
        qualifiers["page"] = page_start
    
    iterator = client.search_issues("", sort="created", order="desc", **qualifiers)
    print(f"Github found {iterator.totalCount} results. Iterating...")

    for pr in iterator:
        # Filter PR out based on characteristics
        stats["total"] += 1

        # If agent didn't review in time, comments could be 0.
        if pr.comments <= 0:
            stats["no_comments"] += 1
            continue

        # Filters PRs authored by Github apps (possibly an AI agent)
        if pr.performed_via_github_app is not None:
            stats["not_user"] += 1
            continue

        # Filters non-users that aren't apps (like Bot types, e.g. dependabot)
        if pr.user.type != 'User':
            stats["not_user"] += 1
            continue

        if stats["total"] >= 5000:
            break
    
    end = time.time()
    print(f"...processed {agent_app_name} in {end - start} seconds")
    print(stats, "\n")

if __name__ == '__main__':
    load_dotenv()
    api_token = os.getenv("GITHUB_API_TOKEN")

    client = Github(
        auth=Auth.Token(api_token),
        per_page=100,
        lazy=True,
    )

    agent_names = [
        "cursor",
        "amazon-q-developer", 
        "chatgpt-codex-connector",
        "gemini-code-assist",
        "sourcery-ai",
        "coderabbitai",
        "copilot-pull-request-reviewer",
    ]

    for agent_name in agent_names:
        find_agent_pull_requests(client, agent_name)

    client.close()