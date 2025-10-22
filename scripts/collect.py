from datetime import date, timedelta
from dotenv import load_dotenv
from github import Github, Auth
import io
import json
import math
import os
import time
from typing import List, Tuple
from urllib.parse import urlparse

pr_url_pattern = r"https://api\.github\.com/repos/([^/]+)/([^/]+)/pulls/(\d+)"

def find_agent_pull_requests(
    client: Github,
    out_file: io.FileIO,
    agent_app_name: str, 
    date_range: Tuple[date, date],
    day_spacing: int,
):
    stats = {
        "total": 0,
        "author_not_user": 0,
    }

    start = time.time()
    print(f"Searching for {agent_app_name}")

    # Initialize the date ranges
    global_from_date, global_to_date = date_range
    from_date, to_date = global_to_date, global_to_date

    while from_date > global_from_date:
        to_date = from_date - timedelta(days = 1)

        # Space the date range in chunks to avoid the 1,000 response maximum API limit
        from_date = to_date - timedelta(days = day_spacing - 1)
        if from_date < global_from_date:
            from_date = global_from_date
    
        from_date_str = date.strftime(from_date, "%Y-%m-%d")
        to_date_str = date.strftime(to_date, "%Y-%m-%d")

        query_options = [
            "is:pr",
            "is:merged",
            f"created:{from_date_str}..{to_date_str}",
            "review:required",
            f"reviewed-by:app/{agent_app_name}",
            "comments:>0",
        ]

        iterator = client.search_issues(
            query=" ".join(query_options),
            sort="created",
            order="desc",
        )

        print(f"\tLoading page: {from_date_str}—{to_date_str}: {iterator.totalCount} results")

        for pr in iterator:
            # Filter PR out based on characteristics
            stats["total"] += 1

            # Filters PRs authored by Github apps (possibly an AI agent)
            if pr.performed_via_github_app is not None:
                stats["author_not_user"] += 1
                continue

            # Filters non-users that aren't apps (like Bot types, e.g. dependabot)
            if pr.user.type != 'User':
                stats["author_not_user"] += 1
                continue

            # Keep this PR
            pr_url = pr.pull_request.url
            _, repo_owner, repo_name, _, _ = urlparse(pr_url).path.strip("/").split("/")

            #
            # WARNING: Don't rely on PyGithub-fabricated attributes, they cause additional API calls
            #          and slow the whole process down. Rely only on real API response properties!
            #

            output = {
                "repo_url": pr.repository_url,
                "repo_owner": repo_owner,
                "repo_name": repo_name,
                "number": pr.number,
                "title": pr.title,
                "author": pr.user.login,
                "comments": pr.comments,
                "html_url": pr.pull_request.html_url,
                "created": pr.created_at.isoformat(),
                "merged": pr.pull_request.merged_at.isoformat(),
            }

            json.dump(output, file)
            file.write('\n')
    
    end = time.time()
    print(f"Processed {agent_app_name} in {math.floor(end - start)} seconds")
    print(stats, "\n")


if __name__ == '__main__':
    load_dotenv()
    api_token = os.getenv("GITHUB_API_TOKEN")
    from_date = date.strptime(os.getenv("COLLECT_FROM_DATE"), "%Y-%m-%d")
    to_date = date.strptime(os.getenv("COLLECT_TO_DATE"), "%Y-%m-%d")

    client = Github(
        auth=Auth.Token(api_token),
        per_page=100,
        lazy=True,
    )

    client.requester.setDebugFlag(True)

    # Aim for ~500 results per page
    # Tuple format: (agent_name, day_spacing)
    agents: List[Tuple[str, int]] = [
        ("amazon-q-developer", 30),
        ("cursor", 15),
        ("sourcery-ai", 10),
        ("chatgpt-codex-connector", 8),
        ("gemini-code-assist", 5),
        ("coderabbitai", 3),
        ("copilot-pull-request-reviewer", 1),
    ]

    repo_dir = os.path.join(os.path.dirname(__file__), "..", "data", "pull_requests")

    for (agent_name, day_spacing) in agents:
        with open(os.path.join(repo_dir, f"{agent_name}.txt"), "w") as file:
            find_agent_pull_requests(
                client=client, 
                out_file=file, 
                agent_app_name=agent_name, 
                date_range=(from_date, to_date), 
                day_spacing=day_spacing,
            )

    client.close()