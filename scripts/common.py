from dotenv import load_dotenv
from github import Github, Auth
import os
from typing import Tuple

pr_dir = os.path.join(os.path.dirname(__file__), "..", "data", "pull_requests")
pr_review_dir = os.path.join(os.path.dirname(__file__), "..", "data", "pull_request_reviews")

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