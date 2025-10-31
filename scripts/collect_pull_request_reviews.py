from datetime import date, timedelta
from github import Github
from github.PaginatedList import PaginatedList
from github.PullRequestReview import PullRequestReview
import io
import json
import math
import os
import time
from typing import List, Tuple
from urllib.parse import urlparse

from common import *

pr_url_pattern = r"https://api\.github\.com/repos/([^/]+)/([^/]+)/pulls/(\d+)"

def find_agent_pull_requests(
    client: Github,
    pr_file: io.FileIO,
    review_file: io.FileIO,
    agent_app_name: str, 
    date_range: Tuple[date, date],
    day_spacing: int,
):
    stats = {
        "pr_total": 0,
        "pr_author_not_user": 0,
        "pr_no_reviews": 0,
        "pr_reviewed_by_other_bots": 0,
        "review_total": 0,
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

        pr_iterator = client.search_issues(
            query=" ".join(query_options),
            sort="created",
            order="desc",
        )

        print(f"\tLoading page: {from_date_str}—{to_date_str}: {pr_iterator.totalCount} results")

        for pr in pr_iterator:
            # Filter PR out based on characteristics
            stats["pr_total"] += 1

            # Filters PRs authored by Github apps (possibly an AI agent)
            if pr.performed_via_github_app is not None:
                stats["pr_author_not_user"] += 1
                continue

            # Filters non-users that aren't apps (like Bot types, e.g. dependabot)
            if pr.user.type != 'User':
                stats["pr_author_not_user"] += 1
                continue

            pr_url = pr.pull_request.url
            _, repo_owner, repo_name, _, _ = urlparse(pr_url).path.strip("/").split("/")

            # Look for reviews for this PR. 
            # Using this hack because getting a real PullRequest from the library uses another API call.
            # See: https://github.com/PyGithub/PyGithub/blob/main/github/PullRequest.py#L777
            reviews = PaginatedList(PullRequestReview, pr.requester, f"{pr_url}/reviews", None)
            if reviews.totalCount == 0:
                stats["pr_no_reviews"] += 1
                continue

            pr_reviews = []

            skip_pr = False
            for review in reviews:
                # Filters PRs reviewed by multiple bots
                if review.user.type == "Bot" and review.user.login.removesuffix("[bot]") != agent_app_name:
                    skip_pr = True
                    print(f"\tFound review by other bot: {review.user.login}")
                    stats["pr_reviewed_by_other_bots"] += 1
                    break

                pr_reviews.append({
                    "id": review.id,
                    "url": f"{pr_url}/reviews/{review.id}",
                    "state": review.state,
                    "target_commit": review.commit_id,
                    "submitted_at": review.submitted_at.isoformat(),
                    "pr_id": pr.id,
                    "pr_url": review.pull_request_url,
                    "html_url": review.html_url,
                    "body": review.body,
                })

            if skip_pr:
                continue

            stats["review_total"] += reviews.totalCount

            #
            # WARNING: Don't rely on PyGithub-fabricated attributes, they cause additional API calls
            #          and slow the whole process down. Rely only on real API response properties!
            #

            pr_output = {
                "id": pr.id,
                "url": pr.url,
                "repo_owner": repo_owner,
                "repo_name": repo_name,
                "number": pr.number,
                "title": pr.title,
                "author": pr.user.login,
                "comments": pr.comments,
                "html_url": pr.pull_request.html_url,
                "repo_url": pr.repository_url,
                "created_at": pr.created_at.isoformat(),
                "merged_at": pr.pull_request.merged_at.isoformat(),
            }

            json.dump(pr_output, pr_file)
            pr_file.write('\n')

            for review in pr_reviews:
                json.dump(review, review_file)
                review_file.write('\n')
    
    end = time.time()
    print(f"Processed {agent_app_name} in {math.floor(end - start)} seconds")
    print(stats, "\n")


if __name__ == '__main__':
    api_token, = load_env()
    from_date = date.strptime(os.getenv("COLLECT_FROM_DATE"), "%Y-%m-%d")
    to_date = date.strptime(os.getenv("COLLECT_TO_DATE"), "%Y-%m-%d")

    client = get_github_client(api_token)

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

    all_agent_names = list(map(lambda t: t[0], agents))

    for (agent_name, day_spacing) in agents:
        with (
            open(os.path.join(pr_dir, f"{agent_name}.jsonl"), "w") as pr_file,
            open(os.path.join(pr_review_dir, f"{agent_name}.jsonl"), "w") as review_file,
        ):
            find_agent_pull_requests(
                client=client, 
                agent_app_name=agent_name, 
                pr_file=pr_file, 
                review_file=review_file,
                date_range=(from_date, to_date), 
                day_spacing=day_spacing,
            )

    client.close()