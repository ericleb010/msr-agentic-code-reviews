from dotenv import load_dotenv
from github import Github, Auth
import os
from typing import Tuple

# Exhaustive data collection
pr_dir = os.path.join(os.path.dirname(__file__), "..", "data", "pull_requests")
pr_review_dir = os.path.join(os.path.dirname(__file__), "..", "data", "pull_request_reviews")

# Sampled data collection
sampled_pr_review_dir = os.path.join(os.path.dirname(__file__), "..", "data", "pull_request_reviews_sampled")
sampled_pr_review_comment_dir = os.path.join(os.path.dirname(__file__), "..", "data", "rq1_review_comments_sampled")
sampled_pr_review_commit_dir = os.path.join(os.path.dirname(__file__), "..", "data", "rq1_review_commits_sampled")
clone_pairs_dir = os.path.join(os.path.dirname(__file__), "..", "data", "rq1_clone_pairs")
clone_pairs_annotated_dir = os.path.join(os.path.dirname(__file__), "..", "data", "rq1_clone_pairs_annotated")
sampled_pr_response_comments_dir = os.path.join(os.path.dirname(__file__), "..", "data", "rq2_response_comments_sampled")

# RQ3 - Semantic analysis
rq3_review_threads_dir = os.path.join(os.path.dirname(__file__), "..", "data", "rq3_review_threads")
rq3_classified_dir = os.path.join(os.path.dirname(__file__), "..", "data", "rq3_classified")

def load_env() -> Tuple[str]:
    load_dotenv()

    return (
        os.getenv("GITHUB_API_TOKEN"),
    )

def get_github_client(api_token: str, seconds_between_requests: float = None) -> Github:
    return Github(
        auth=Auth.Token(api_token),
        per_page=100,
        seconds_between_requests=seconds_between_requests,
        lazy=True,
    )
