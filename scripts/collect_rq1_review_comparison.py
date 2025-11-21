from datetime import datetime, timezone
from github import Github
from github.Commit import Commit
from github.Comparison import Comparison
from github.GithubObject import _NotSetType
from github.File import File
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

def find_agent_review_comments(
    client: Github,
    agent_app_name: str,
    review_count: int,
    review_file: io.FileIO,
    review_comment_file: io.FileIO,
    review_commit_file: io.FileIO,
):
    # If value is a list, then we need to remove the review IDs from our dataset and re-sample.
    stats = {
        "reviews": 0,
        "reviews_no_comments": 0,
        "reviews_too_many_comments": 0,
        "reviews_no_review_commits": 0,
        "reviews_with_rewritten_tree": 0,
        "reviews_could_not_reach": 0,
        "reviews_not_by_agent": 0,
        "review_comments_total": 0,
        "review_comments_not_start_of_thread": 0,
        "review_comments_no_suggestion": 0,
        "review_commits_total": 0,
        "review_commit_files": 0,
        "review_commits_from_merge": 0,
    }

    log_count = 0
    number_of_logs = 10
    progress_log_spacing = review_count / number_of_logs
    start = time.time()

    print(f"Searching samples for {agent_app_name}")
    agent_app_login = f"{agent_app_name}[bot]"

    for review_json_str in review_file:
        stats["reviews"] += 1

        # Report percentage at regular intervals
        if stats["reviews"] >= math.ceil((log_count + 1) * progress_log_spacing):
            log_count += 1
            print(f"Progress report: {round(log_count * (100 / number_of_logs))}%")

        review_json = json.loads(review_json_str)

        if review_json["user_login"] != agent_app_login:
            stats["reviews_not_by_agent"] += 1
            continue

        # See: https://github.com/PyGithub/PyGithub/blob/22263b72f11af16a4fc616159d01bba57771fa51/github/PullRequest.py#L700
        review_url = review_json["url"]
        comments = PaginatedList(PullRequestComment, client.requester, f"{review_url}/comments", None)

        review_comments = []
        reviewed_files = []
        skip_review = False

        try:
            for comment in comments:
                try:
                    # Ignore any reply comments, since we're looking for review content.
                    # Warning suppression: the typing is incorrect here -- in_reply_to_id is optional.
                    if not isinstance(comment._in_reply_to_id, _NotSetType): # type: ignore
                        stats["review_comments_not_start_of_thread"] += 1
                        continue

                    # Ignore any reply comments that don't have a suggested code snippet.
                    if comment.body.rfind("```suggestion") == -1:
                        stats["review_comments_no_suggestion"] += 1
                        continue

                    reviewed_files.append(comment.path)

                    # Some of these properties will force a call to /pulls/comments/{comment_id}.
                    review_comments.append({
                        "id": comment.id,
                        "url": comment.url,
                        "review_id": comment.pull_request_review_id,
                        "pr_url": comment.pull_request_url,
                        "user_login": comment.user.login,
                        "user_type": comment.user.type,
                        "reactions": comment.reactions,
                        "created_at": comment.created_at.isoformat(),
                        "html_url": comment.html_url,
                        "file_path": comment.path,
                        "start_side": comment.start_side,
                        "side": comment.side,
                        "original_start_line": comment.original_start_line,
                        "original_line": comment.original_line,
                        "start_line": comment.start_line,
                        "line": comment.line,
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

        except Exception:
            stats["reviews_could_not_reach"] += 1
            skip_review = True

        if skip_review:
            continue

        if len(review_comments) == 0:
            stats["reviews_no_comments"] += 1
            continue

        stats["review_comments_total"] += len(review_comments)

        # See: https://github.com/PyGithub/PyGithub/blob/22263b72f11af16a4fc616159d01bba57771fa51/github/PullRequest.py#L707
        pr_url = review_json["pr_url"]
        commits = PaginatedList(Commit, client.requester, f"{pr_url}/commits", None)

        review_commit_ids = []
        repo_url_base = ""
        latest_commit_date = datetime(1, 1, 1, tzinfo=timezone.utc)
        target_commit_sha = review_json["target_commit"]

        found_review_commit = False
        found_merge_commit = False
        for commit in commits:
            try:
                commit_sha = commit.sha
                commit_date = commit.commit.committer.date
                repo_url_base = commit.url.removesuffix(f"/commits/{commit_sha}")

                if commit_sha == target_commit_sha:
                    found_review_commit = True

                # Ignore any commits that occurred before the review.
                if commit_date < datetime.fromisoformat(review_json["submitted_at"]):
                    continue

                # The assumption is that commits are returned in date-ascending order. Empirically this seems to be true.
                # The API doesn't allow us to guarantee this unfortunately.
                if latest_commit_date > commit_date:
                    print(f"WARNING: Found an API call with commit dates out of order! Found SHA: {commit_sha}")
                else:
                    latest_commit_date = commit_date
                
                # Ignore merge commits, but flag the review for it
                if len(commit.parents) > 1:
                    stats["review_commits_from_merge"] += 1
                    found_merge_commit = True
                    continue
                
                review_commit_ids.append(commit_sha)

            except Exception:
                print(f"Got error on review commit: {commit.url}")
                print(traceback.format_exc())

        # Skip reviews which have been force-pushed to exclude the reviewed commit.
        if not found_review_commit:
            stats["reviews_with_rewritten_tree"] += 1
            continue

        # Stop if review didn't have any commits after the reviewed one.
        if len(review_commit_ids) == 0:
            continue

        stats["review_commits_total"] += len(review_commit_ids)

        patches = []

        try:
            # See: https://github.com/PyGithub/PyGithub/blob/22263b72f11af16a4fc616159d01bba57771fa51/github/Repository.py#L1378
            compare_url = f"{repo_url_base}/compare/{target_commit_sha}...{review_commit_ids[-1]}"
            headers, data = client.requester.requestJsonAndCheck("GET", compare_url, {"page": 1, "per_page": 250})
            comparison = Comparison(client.requester, headers, data, completed=True)

            def filename_matcher(changed_file: File) -> bool:
                if changed_file.previous_filename is not None:
                    return changed_file.previous_filename in reviewed_files
                
                return changed_file.filename in reviewed_files

            changed_files = list(filter(filename_matcher, comparison.files))
            stats["review_commit_files"] += len(changed_files)

            for changed_file in changed_files:
                patches.append({
                    "review_id": review_json["id"],
                    "review_url": review_json["url"],
                    "review_html_url": review_json["html_url"],
                    "pr_url": review_json["pr_url"],
                    "compare_url": comparison.url,
                    "compare_html_url": comparison.html_url,
                    "base_sha": target_commit_sha,
                    "final_sha": review_commit_ids[-1],
                    "found_merge_commit": found_merge_commit,
                    "total_commits": comparison.total_commits,
                    "file_path": changed_file.filename,
                    "patch": changed_file.patch,
                })

        except Exception:
            print(f"Got error on comparison: {compare_url}")
            print(traceback.format_exc())

        for comment in review_comments:
            json.dump(comment, review_comment_file)
            review_comment_file.write('\n')

        for patch in patches:
            json.dump(patch, review_commit_file)
            review_commit_file.write('\n')

    end = time.time()
    print(f"Processed samples for {agent_app_name} in {math.floor(end - start)} seconds")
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
        file_extension = review_file_path.suffix

        # Skip other files in the archive
        if file_extension != ".jsonl":
            continue

        review_count = 0
        with open(review_file_path, "rb") as f:
            review_count = sum(1 for _ in f)

        with (
            open(review_file_path, "r") as review_file,
            open(os.path.join(sampled_pr_review_comment_dir, f"{agent_name}.jsonl"), "a") as review_comment_file,
            open(os.path.join(sampled_pr_review_commit_dir, f"{agent_name}.jsonl"), "a") as review_commit_file,
        ):
            find_agent_review_comments(
                client=client,
                agent_app_name=agent_name,
                review_count=review_count,
                review_file=review_file,
                review_comment_file=review_comment_file,
                review_commit_file=review_commit_file,
            )

    client.close()
