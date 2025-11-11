from datetime import datetime
from github import Github
from github.GithubObject import _NotSetType
from github.PaginatedList import PaginatedList
from github.PullRequestComment import PullRequestComment
import io
import json
import logging
import math
import os
import pathlib
import time
import traceback

from common import *

MAX_COMMENTS_PER_REVIEW = 20

def find_review_response_comments(
    client: Github,
    agent_app_name: str,
    review_comments_count: int,
    review_comments_file: io.FileIO,
    response_comments_file: io.FileIO,
):
    stats = {
        "review_comments": 0,
        "review_comments_no_response": 0,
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
        review_comment_author = review_comment_json["user_login"]
        review_comment_created = datetime.fromisoformat(review_comment_json["created_at"])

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

    end = time.time()
    print(f"Processed samples for {agent_app_name} in {math.floor(end - start)} seconds")
    print(stats, "\n")

if __name__ == '__main__':
    api_token, = load_env()

    client = get_github_client(api_token, seconds_between_requests=0.25)
    # client.requester._logger.setLevel(logging.DEBUG)

    sampled_pr_review_comment_dir_path = pathlib.Path(sampled_pr_review_comment_dir)
    if not os.path.isdir(sampled_pr_review_comment_dir_path):
        print(f"directory {sampled_pr_review_dir} is not present, or is still zipped")
        exit(1)

    for review_comments_file_path in sampled_pr_review_comment_dir_path.iterdir():
        agent_name = review_comments_file_path.stem

        review_comments_count = 0
        with open(review_comments_file_path, "rb") as f:
            review_comments_count = sum(1 for _ in f)

        with (
            open(review_comments_file_path, "r") as review_comments_file,
            open(os.path.join(sampled_pr_response_comments_dir, f"{agent_name}.jsonl"), "a") as response_comments_file,
        ):
            find_review_response_comments(
                client=client,
                agent_app_name=agent_name,
                review_comments_count=review_comments_count,
                review_comments_file=review_comments_file,
                response_comments_file=response_comments_file,
            )

    client.close()
