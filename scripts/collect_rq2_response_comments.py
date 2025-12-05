from datetime import datetime
from github import Github
from github.GithubObject import _NotSetType
from github.PaginatedList import PaginatedList
from github.PullRequestComment import PullRequestComment
import io
import json
import math
import os
import pathlib
import time
import traceback

from common import *

def load_rejected_review_comment_ids(
    clone_pairs_annotated_dir: str,
    agent: str,
) -> set:
    """
    Load review comment IDs marked as not accepted (is_clone: false)

    Returns:
        Set of review_comment_ids that were rejected
    """
    clone_pairs_file = os.path.join(clone_pairs_annotated_dir, f"{agent}.jsonl")
    rejected_ids = set()

    if not os.path.exists(clone_pairs_file):
        print(f"Warning: Could not find clone pairs file at {clone_pairs_file}")
        return rejected_ids

    with open(clone_pairs_file, "r") as f:
        for line in f:
            pair = json.loads(line)
            if not pair.get("is_clone", True):
                rejected_ids.add(pair["review_comment_id"])

    return rejected_ids

def find_review_response_comments(
    client: Github,
    agent_app_name: str,
    review_comments_count: int,
    review_comments_file: io.FileIO,
    response_comments_file: io.FileIO,
    rejected_review_comment_ids: set,
):
    stats = {
        "review_comments": 0,
        "review_comments_accepted": 0,
        "review_comments_rejected": 0,
        "review_comments_no_response": 0,
        "review_comments_unreachable": 0,
        "response_comments_total": 0,
        "author_response_comments_total": 0,
    }

    progress = 0 # out of 100
    progress_log_spacing = review_comments_count / 100

    start = time.time()
    print(f"Searching samples for {agent_app_name}")

    for review_comment_json_str in review_comments_file:
        stats["review_comments"] += 1

        # Report percentage at regular intervals
        if stats["review_comments"] >= math.ceil((progress + 1) * progress_log_spacing):
            progress = math.floor(stats["review_comments"] / progress_log_spacing)
            print(f"Progress report: {progress}%")

        review_comment_json = json.loads(review_comment_json_str)
        review_comment_id = review_comment_json["id"]

        # Skip if this review comment was accepted
        if review_comment_id not in rejected_review_comment_ids:
            stats["review_comments_accepted"] += 1
            continue

        # If we get here, the comment was rejected
        stats["review_comments_rejected"] += 1

        review_comment_author = review_comment_json["user_login"]
        review_comment_created = datetime.fromisoformat(review_comment_json["created_at"])

        # Wrap entire comment fetching to handle 404s
        try:
            # See: https://github.com/PyGithub/PyGithub/blob/22263b72f11af16a4fc616159d01bba57771fa51/github/PullRequest.py#L688
            pr_url = review_comment_json["pr_url"]
            comments = PaginatedList(
                PullRequestComment, 
                client.requester, 
                f"{pr_url}/comments", 
                {"since": review_comment_created.strftime("%Y-%m-%dT%H:%M:%SZ")},
            )

            response_comments = []

            for comment in comments:
                try:
                    # Ignore any PR comments not in response to our target review comment.
                    # Warning suppression: the typing is incorrect here -- in_reply_to_id is optional.
                    if isinstance(comment._in_reply_to_id, _NotSetType): # type: ignore
                        continue

                    if comment.in_reply_to_id != review_comment_id:
                        continue

                    # Track when the agent responds to its own thread.
                    is_original_reviewer = False
                    if comment.user.login == review_comment_author:
                        stats["author_response_comments_total"] += 1
                        is_original_reviewer = True

                    response_comments.append({
                        "id": comment.id,
                        "url": comment.url,
                        "in_reply_to_id": review_comment_id,
                        "user_login": comment.user.login,
                        "user_type": comment.user.type,
                        "is_original_reviewer": is_original_reviewer,
                        "reactions": comment.reactions,
                        "created_at": comment.created_at.isoformat(),
                        "html_url": comment.html_url,
                        "body": comment.body,
                    })

                except Exception:
                    print(f"Got error on response comment: {comment.url}")
                    print(traceback.format_exc())

            if len(response_comments) == 0:
                stats["review_comments_no_response"] += 1
                continue

            stats["response_comments_total"] += len(response_comments)

            for comment in response_comments:
                json.dump(comment, response_comments_file)
                response_comments_file.write('\n')

        except Exception as e:
            print(f"Got error fetching comments for review comment {review_comment_id} (PR: {review_comment_json.get('pr_url', 'unknown')}): {e}")
            stats["review_comments_unreachable"] += 1
            continue

    end = time.time()
    print(f"Processed samples for {agent_app_name} in {math.floor(end - start)} seconds")
    print(stats, "\n")

if __name__ == '__main__':
    api_token, = load_env()

    client = get_github_client(api_token, seconds_between_requests=0.25)
    # client.requester._logger.setLevel(logging.DEBUG)

    sampled_pr_review_comment_dir_path = pathlib.Path(sampled_pr_review_comment_dir)
    if not os.path.isdir(sampled_pr_review_comment_dir_path):
        print(f"directory {sampled_pr_review_comment_dir} is not present, or is still zipped")
        exit(1)

    # Check clone pairs annotated directory exists
    if not os.path.isdir(clone_pairs_annotated_dir):
        print(f"directory {clone_pairs_annotated_dir} is not present, or is still zipped")
        exit(1)

    for review_comments_file_path in sampled_pr_review_comment_dir_path.iterdir():
        agent_name = review_comments_file_path.stem
        file_extension = review_comments_file_path.suffix

        # Skip other files in the archive
        if file_extension != ".jsonl":
            continue

        # Load rejected review comment IDs for this agent
        rejected_ids = load_rejected_review_comment_ids(
            clone_pairs_annotated_dir, agent_name
        )

        print(f"Found {len(rejected_ids)} rejected review comments for {agent_name}")

        # Open output file first to ensure it's created
        output_file_path = os.path.join(
            sampled_pr_response_comments_dir, f"{agent_name}.jsonl"
        )

        # Check if this agent is already completed
        if os.path.exists(output_file_path):
            existing_count = 0
            with open(output_file_path, "rb") as f:
                existing_count = sum(1 for _ in f)

            if existing_count > 0:
                print(f"Agent {agent_name} already has {existing_count} responses collected, skipping")
                continue

        review_comments_count = 0
        with open(review_comments_file_path, "rb") as f:
            review_comments_count = sum(1 for _ in f)

        if review_comments_count == 0:
            print(f"No review comments found for {agent_name}, skipping")
            open(output_file_path, "a").close()
            continue

        # Process if we have data
        with (
            open(review_comments_file_path, "r") as review_comments_file,
            open(output_file_path, "a") as response_comments_file,
        ):
            find_review_response_comments(
                client=client,
                agent_app_name=agent_name,
                review_comments_count=review_comments_count,
                review_comments_file=review_comments_file,
                response_comments_file=response_comments_file,
                rejected_review_comment_ids=rejected_ids,
            )

    client.close()
