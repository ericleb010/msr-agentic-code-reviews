"""
Utility functions for sampling agentic reviews with author uniqueness and
active period constraints
"""

import json
import os
import pandas as pd
import random
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def load_pr_data(pr_dir: str, agent: str) -> Dict[int, dict]:
    """Load PR data for an agent, indexed by PR id"""
    pr_file = os.path.join(pr_dir, f"{agent}.jsonl")
    prs_by_id = {}

    with open(pr_file, "r") as f:
        for line in f:
            pr = json.loads(line)
            prs_by_id[pr["id"]] = pr

    return prs_by_id


def load_sampling_config(sampled_output_dir: str) -> Dict:
    """
    Load sampling configuration from EDA notebook

    Returns:
        Dictionary with:
        - sampling_strategy: 'global_uniqueness' or 'per_agent_uniqueness'
        - active_periods: dict mapping agent to {"start": iso_string, "end": iso_string}
        - sample_sizes: dict mapping agent to int sample size
        - parameters: dict with EDA parameters used
        - estimates: dict with estimated totals
    """
    config_file = os.path.join(sampled_output_dir, "sampling_config.json")

    with open(config_file, "r") as f:
        return json.load(f)


def parse_active_periods(config: Dict) -> Dict[str, Tuple[datetime, datetime]]:
    """
    Parse active periods from sampling config into datetime tuples

    Args:
        config: Sampling configuration dict from load_sampling_config()

    Returns:
        Dictionary mapping agent name to (start_datetime, end_datetime)
    """
    active_periods = {}

    for agent, periods in config["active_periods"].items():
        active_periods[agent] = (
            datetime.fromisoformat(periods["start"]),
            datetime.fromisoformat(periods["end"]),
        )

    return active_periods


def filter_reviews_by_active_period(
    reviews: List[dict], start: datetime, end: datetime
) -> List[dict]:
    """Filter reviews to only those submitted within the active period"""
    filtered = []

    for review in reviews:
        submitted_at = datetime.fromisoformat(review["submitted_at"])
        if start <= submitted_at <= end:
            filtered.append(review)

    return filtered


def load_reviews(
    review_dir: str,
    agent: str,
    active_period: Optional[Tuple[datetime, datetime]] = None,
) -> List[dict]:
    """
    Load all reviews for an agent, optionally filtered to active period

    Args:
        review_dir: Directory containing review JSONL files
        agent: Agent name
        active_period: Optional (start, end) datetime tuple to filter reviews
    """
    review_file = os.path.join(review_dir, f"{agent}.jsonl")
    reviews = []

    with open(review_file, "r") as f:
        for line in f:
            reviews.append(json.loads(line))

    # Filter to active period if provided
    if active_period is not None:
        start, end = active_period
        reviews = filter_reviews_by_active_period(reviews, start, end)

    return reviews

def load_review_comments(
    review_comments_dir: str,
    agent: str,
) -> List[dict]:
    """
    Load all review comments for an agent

    Args:
        review_comments_dir: Directory containing review comment JSONL files
        agent: Agent name
    """
    review_comments_file = os.path.join(review_comments_dir, f"{agent}.jsonl")
    review_comments = []

    with open(review_comments_file, "r") as f:
        for line in f:
            review_comments.append(json.loads(line))

    return review_comments

def load_post_review_patch(
    pr_commits_dir: str,
    agent: str,
) -> List[dict]:
    """
    Load all post-review patches for a PR

    Args:
        pr_commits_dir: Directory containing PR commit JSONL files
        agent: Agent name
    """
    pr_commits_file = os.path.join(pr_commits_dir, f"{agent}.jsonl")
    pr_commits = []

    with open(pr_commits_file, "r") as f:
        for line in f:
            pr_commits.append(json.loads(line))

    return pr_commits

def load_code_clone_pairs(
    code_clones_annotated_dir: str,
    agent: str,
) -> List[dict]:
    """
    Load all annotated code clones for a PR

    Args:
        code_clones_annotated_dir: Directory containing annotated code clone JSONL files
        agent: Agent name
    """
    code_clones_annotated_file = os.path.join(code_clones_annotated_dir, f"{agent}.jsonl")
    code_clones_annotated = []

    with open(code_clones_annotated_file, "r") as f:
        for line in f:
            code_clones_annotated.append(json.loads(line))

    return code_clones_annotated

def sample_per_agent_uniqueness(
    pr_dir: str,
    review_dir: str,
    agent: str,
    target_n: int,
    seed: int,
    active_period: Optional[Tuple[datetime, datetime]] = None,
) -> Tuple[List[dict], Dict]:
    """
    Sample PRs (one per unique author) and return all reviews for those PRs

    Args:
        active_period: Optional (start, end) to filter to active period only

    Returns:
        List of all reviews for sampled PRs, stats dict
    """
    prs_by_id = load_pr_data(pr_dir, agent)
    reviews = load_reviews(review_dir, agent, active_period=active_period)

    # Group reviews by PR, then group PRs by author
    reviews_by_pr = defaultdict(list)
    for review in reviews:
        reviews_by_pr[review["pr_id"]].append(review)

    prs_by_author = defaultdict(list)
    for pr_id in reviews_by_pr.keys():
        pr = prs_by_id[pr_id]
        author = pr["author"]
        prs_by_author[author].append(pr_id)

    # Sample one PR per author
    random.seed(seed)
    authors = list(prs_by_author.keys())
    random.shuffle(authors)

    sampled_reviews = []
    sampled_authors = []
    sampled_prs = []

    for author in authors[:target_n]:
        # Randomly pick one PR from this author
        pr_id = random.choice(prs_by_author[author])

        # Get all reviews for this PR
        pr_reviews = reviews_by_pr[pr_id]
        sampled_reviews.extend(pr_reviews)
        sampled_authors.append(author)
        sampled_prs.append(pr_id)

    stats = {
        "agent": agent,
        "total_reviews": len(reviews),
        "total_prs_with_reviews": len(reviews_by_pr),
        "unique_authors": len(prs_by_author),
        "target_n": target_n,
        "sampled_n_prs": len(sampled_prs),
        "sampled_n_reviews": len(sampled_reviews),
        "sampled_authors": sampled_authors,
        "sampled_pr_ids": sampled_prs,
    }

    return sampled_reviews, stats


def sample_global_uniqueness(
    pr_dir: str,
    review_dir: str,
    agents: List[str],
    target_sizes: Dict[str, int],
    seed: int,
    active_periods: Optional[Dict[str, Tuple[datetime, datetime]]] = None,
) -> Tuple[Dict[str, List[dict]], Dict]:
    """
    Sample PRs ensuring each author appears in at most one agent's sample

    Args:
        active_periods: Optional dict mapping agent to (start, end) datetime tuples

    Returns:
        All reviews for sampled PRs, stats

    Raises:
        KeyError: If agent not found in target_sizes
    """
    all_prs = {}
    all_reviews_by_agent = {}

    for agent in agents:
        all_prs[agent] = load_pr_data(pr_dir, agent)

        # Get active period for this agent if available
        agent_active_period = None
        if active_periods is not None:
            agent_active_period = active_periods.get(agent)

        all_reviews_by_agent[agent] = load_reviews(
            review_dir, agent, active_period=agent_active_period
        )

    # Build PR-level data structs
    # For each agent: reviews grouped by PR, then PRs grouped by author
    reviews_by_pr_by_agent = {}
    prs_by_author_by_agent = {}

    for agent in agents:
        reviews = all_reviews_by_agent[agent]
        prs = all_prs[agent]

        # Group reviews by PR
        reviews_by_pr = defaultdict(list)
        for review in reviews:
            reviews_by_pr[review["pr_id"]].append(review)

        reviews_by_pr_by_agent[agent] = reviews_by_pr

        # Group PRs by author
        prs_by_author = defaultdict(list)
        for pr_id in reviews_by_pr.keys():
            pr = prs[pr_id]
            author = pr["author"]
            prs_by_author[author].append(pr_id)

        prs_by_author_by_agent[agent] = prs_by_author

    # Assign each author to their first agent chronologically
    # Use the earliest review submission for any of their PRs
    author_first_review = {}  # author -> (agent, datetime)

    for agent in agents:
        reviews = all_reviews_by_agent[agent]
        prs = all_prs[agent]

        for review in reviews:
            pr = prs[review["pr_id"]]
            author = pr["author"]
            review_date = datetime.fromisoformat(review["submitted_at"])

            if author not in author_first_review:
                author_first_review[author] = (agent, review_date)
            else:
                existing_agent, existing_date = author_first_review[author]
                if review_date < existing_date:
                    author_first_review[author] = (agent, review_date)

    # Map authors to their first agent
    author_first_agent = {
        author: agent for author, (agent, _) in author_first_review.items()
    }

    # Filter PRs by author assignment
    assigned_prs_by_author_by_agent = {}
    for agent in agents:
        prs_by_author = prs_by_author_by_agent[agent]

        assigned_prs = {}
        for author, pr_ids in prs_by_author.items():
            if author_first_agent[author] == agent:
                assigned_prs[author] = pr_ids

        assigned_prs_by_author_by_agent[agent] = assigned_prs

    # Sample from each agent
    random.seed(seed)
    sampled_by_agent = {}
    stats_by_agent = {}

    for agent in agents:
        target_n = target_sizes[agent]
        prs_by_author = assigned_prs_by_author_by_agent[agent]
        reviews_by_pr = reviews_by_pr_by_agent[agent]

        authors = list(prs_by_author.keys())
        random.shuffle(authors)

        sampled_reviews = []
        sampled_authors = []
        sampled_prs = []

        for author in authors[:target_n]:
            # Randomly pick one PR from this author
            pr_id = random.choice(prs_by_author[author])

            # Get all reviews for this PR
            pr_reviews = reviews_by_pr[pr_id]
            sampled_reviews.extend(pr_reviews)
            sampled_authors.append(author)
            sampled_prs.append(pr_id)

        sampled_by_agent[agent] = sampled_reviews
        stats_by_agent[agent] = {
            "agent": agent,
            "total_reviews": len(all_reviews_by_agent[agent]),
            "total_prs_with_reviews": len(reviews_by_pr),
            "unique_authors_available": len(prs_by_author),
            "target_n": target_n,
            "sampled_n_prs": len(sampled_prs),
            "sampled_n_reviews": len(sampled_reviews),
            "sampled_authors": sampled_authors,
            "sampled_pr_ids": sampled_prs,
        }

    # Overall stats
    total_stats = {
        "total_unique_authors": len(author_first_agent),
        "by_agent": stats_by_agent,
    }

    return sampled_by_agent, total_stats


def write_sampled_reviews(output_dir: str, agent: str, reviews: List[dict]) -> str:
    """Write sampled reviews to output file"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    output_file = output_path / f"{agent}.jsonl"
    with open(output_file, "w") as f:
        for review in reviews:
            json.dump(review, f)
            f.write("\n")

    return output_file.as_posix()

def write_clone_pairs(output_dir: str, agent: str, pairs: List[dict]) -> str:
    """Write clone pairs to output file"""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    output_file = output_path / f"{agent}.jsonl"
    with open(output_file, "w") as f:
        for pair in pairs:
            json.dump(pair, f)
            f.write("\n")

    return output_file.as_posix()


def create_validation_dataframe(
    pr_dir: str, sampled_reviews: List[dict], agent: str
) -> pd.DataFrame:
    """Create DataFrame with review and PR metadata for validation"""
    prs_by_id = load_pr_data(pr_dir, agent)

    records = []
    for review in sampled_reviews:
        pr = prs_by_id[review["pr_id"]]
        records.append(
            {
                "review_id": review["id"],
                "pr_id": review["pr_id"],
                "author": pr["author"],
                "repo_owner": pr["repo_owner"],
                "repo_name": pr["repo_name"],
                "submitted_at": datetime.fromisoformat(review["submitted_at"]),
                "merged_at": datetime.fromisoformat(pr["merged_at"]),
                "pr_comments": pr["comments"],
                "pr_reviews": pr["reviews"],
            }
        )

    return pd.DataFrame(records)


def validate_sample(pr_dir: str, sampled_reviews: List[dict], agent: str) -> Dict:
    """
    Validate sample characteristics and return metrics

    Checks:
    - PR-level author uniqueness (one PR per author)
    - No post-merge reviews
    - Temporal coverage
    - Sample size
    """
    df = create_validation_dataframe(pr_dir, sampled_reviews, agent)

    # Check PR-level author uniqueness
    pr_authors = df.groupby("pr_id")["author"].first()
    author_counts = pr_authors.value_counts()
    duplicate_authors = author_counts[author_counts > 1]

    # Check for post-merge reviews
    df["review_after_merge"] = df["submitted_at"] > df["merged_at"]
    post_merge_count = df["review_after_merge"].sum()

    # Temporal coverage
    date_range = (df["submitted_at"].min(), df["submitted_at"].max())

    validation = {
        "total_review_samples": len(df),
        "total_pr_samples": df["pr_id"].nunique(),
        "unique_authors": pr_authors.nunique(),
        "has_duplicate_authors": len(duplicate_authors) > 0,
        "duplicate_authors": (
            duplicate_authors.to_dict() if len(duplicate_authors) > 0 else {}
        ),
        "post_merge_reviews": int(post_merge_count),
        "date_range": date_range,
        "date_range_days": (date_range[1] - date_range[0]).days,
    }

    return validation

def get_actual_author_counts_from_clone_pairs(
    clone_pairs_dir: str,
    review_dir: str,
    pr_dir: str,
    agent: str,
) -> int:
    # Load clone pairs (has review_id)
    clone_pairs_path = os.path.join(clone_pairs_dir, f"{agent}.jsonl")
    if not os.path.exists(clone_pairs_path):
        return 0

    clone_pairs = load_code_clone_pairs(clone_pairs_dir, agent)

    if len(clone_pairs) == 0:
        return 0

    # Get all review_ids in final dataset
    review_ids = set(item["review_id"] for item in clone_pairs)

    # Load reviews (has id and pr_id)
    reviews = load_reviews(review_dir, agent, active_period=None)

    # Map review_id -> pr_id
    review_to_pr = {review["id"]: review["pr_id"] for review in reviews}

    # Get PR IDs for reviews in final dataset
    pr_ids = set()
    for review_id in review_ids:
        if review_id in review_to_pr:
            pr_ids.add(review_to_pr[review_id])

    # Load PRs (has id and author)
    prs = load_pr_data(pr_dir, agent)

    # Get unique authors for these PRs
    authors = set()
    for pr_id in pr_ids:
        if pr_id in prs:
            authors.add(prs[pr_id]["author"])

    return len(authors)
