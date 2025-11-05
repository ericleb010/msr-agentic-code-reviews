from github import Github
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

MAX_COMMENTS_PER_REVIEW = 20

def find_agent_review_comments(
    client: Github,
    agent_app_name: str,
    review_count: int,
    review_file: io.FileIO,
    review_comment_file: io.FileIO,
):
    stats = {
        "reviews": 0,
        "reviews_no_comments": 0,
        "reviews_too_many_comments": 0,
        "review_comments_total": 0,
        "review_comments_not_start_of_thread": 0,
    }

    progress = 0 # out of 100
    progress_log_spacing = review_count / 100

    start = time.time()
    print(f"Searching for {agent_app_name}")

    for review_json_str in review_file:
        stats["reviews"] += 1

        # Report percentage at regular intervals
        if stats["reviews"] >= (progress + 1) * progress_log_spacing:
            progress += 1
            print(f"Progress report: {progress}%")

        review_json = json.loads(review_json_str)
        review_url = review_json["url"]

        # See: https://github.com/PyGithub/PyGithub/blob/main/github/PullRequest.py#L700
        comments = PaginatedList(PullRequestComment, client.requester, f"{review_url}/comments", None)

        review_comments = []
        skip_review = False

        for comment in comments:
            try:
                # Ignore any reply comments, since we're looking for review content.
                # Warning suppression: the typing is incorrect here -- in_reply_to_id is optional.
                if comment.in_reply_to_id is not None: # type: ignore
                    stats["review_comments_not_start_of_thread"] += 1
                    continue

                # Some of these properties will force a call tos /pulls/comments/{comment_id}.
                review_comments.append({
                    "id": comment.id,
                    "url": comment.url,
                    "pr_review_id": comment.pull_request_review_id,
                    "user_login": comment.user.login,
                    "user_type": comment.user.type,
                    "file_path": comment.path,
                    "diff": comment.diff_hunk,
                    "start_side": comment.start_side,
                    "side": comment.side,
                    "original_start_line": comment.original_start_line,
                    "original_line": comment.original_line,
                    "start_line": comment.start_line,
                    "line": comment.line,
                    "reactions": comment.reactions,
                    "created_at": comment.created_at.isoformat(),
                    "html_url": comment.html_url,
                    "body": comment.body,
                })

            except Exception:
                print(f"Got error on review comment: {comment.url}")
                print(traceback.format_exc())

            # Skip any reviews that would explode our storage.
            if len(review_comments) > MAX_COMMENTS_PER_REVIEW:
                stats["reviews_too_many_comments"] += 1
                skip_review = True
                break

        if skip_review:
            continue

        if len(review_comments) == 0:
            stats["reviews_with_no_comments"] += 1
            continue

        stats["review_comments_total"] += len(review_comments)

        for comment in review_comments:
            json.dump(comment, review_comment_file)
            review_comment_file.write('\n')

    end = time.time()
    print(f"Processed {agent_app_name} in {math.floor(end - start)} seconds")
    print(stats, "\n")

if __name__ == '__main__':
    api_token, = load_env()

    client = get_github_client(api_token, seconds_between_requests=0.25)
    # client.requester._logger.setLevel(logging.DEBUG)

    sampled_pr_review_dir_path = pathlib.Path(sampled_pr_review_dir)
    if not os.path.isdir(sampled_pr_review_dir_path):
        print(f"directory {sampled_pr_review_dir} is not present, or is still zipped")
        exit(1)

    for review_file_path in sampled_pr_review_dir_path.iterdir():
        agent_name = review_file_path.stem

        review_count = 0
        with open(review_file_path, "rbU") as f:
            review_count = sum(1 for _ in f)

        with (
            open(review_file_path, "r") as review_file,
            open(os.path.join(sampled_pr_review_comment_dir, f"{agent_name}.jsonl"), "a") as review_comment_file,
        ):
            find_agent_review_comments(
                client=client,
                agent_app_name=agent_name,
                review_count=review_count,
                review_file=review_file,
                review_comment_file=review_comment_file,
            )

    client.close()
