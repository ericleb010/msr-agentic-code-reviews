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

# Reproducibility
RANDOM_SEED = 42
