"""Shared configuration for MSR agentic code review analysis"""

# Agents to analyze
AGENTS = [
    "chatgpt-codex-connector",
    "coderabbitai",
    "copilot-pull-request-reviewer",
    "cursor",
    "gemini-code-assist",
    "greptile-apps",
    "sourcery-ai",
]

# Data paths
PR_DATA_DIR = "../data/pull_requests"
REVIEW_DATA_DIR = "../data/pull_request_reviews"
SAMPLED_OUTPUT_DIR = "../data/pull_request_reviews_sampled"
REVIEW_COMMENT_OUTPUT_DIR = "../data/rq1_review_comments_sampled"
PR_COMMIT_OUTPUT_DIR = "../data/rq1_review_commits_sampled"
CLONE_PAIR_OUTPUT_DIR = "../data/rq1_clone_pairs"
CLONE_PAIR_ANNOTATED_OUTPUT_DIR = "../data/rq1_clone_pairs_annotated"
REVIEW_THREADS_DIR = "../data/rq3_review_threads"

# Reproducibility
RANDOM_SEED = 42
