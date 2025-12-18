import json
import os
import pathlib
from collections import defaultdict

from common import (
    sampled_pr_review_comment_dir,
    sampled_pr_response_comments_dir,
)

def load_bot_comments(bot_comments_file: str) -> dict:
    bot_comments = {}

    with open(bot_comments_file, "r") as f:
        for line in f:
            comment = json.loads(line)
            bot_comments[comment["id"]] = comment

    return bot_comments

def load_response_comments(response_comments_file: str) -> dict:
    responses_by_bot_comment = defaultdict(list)

    if not os.path.exists(response_comments_file):
        return responses_by_bot_comment

    with open(response_comments_file, "r") as f:
        for line in f:
            response = json.loads(line)
            bot_comment_id = response["in_reply_to_id"]
            responses_by_bot_comment[bot_comment_id].append(response)

    return responses_by_bot_comment

def create_review_threads(
    agent_name: str,
    bot_comments: dict,
    responses_by_bot_comment: dict,
    output_file: str,
):
    review_threads_with_responses = []
    stats = {
        "total_bot_comments": len(bot_comments),
        "with_responses": 0,
        "without_responses": 0,
    }

    for bot_comment_id, bot_comment in bot_comments.items():
        responses = responses_by_bot_comment.get(bot_comment_id, [])

        # Skip if no responses 
        if len(responses) == 0:
            stats["without_responses"] += 1
            continue

        # Sort responses chronologically
        responses_sorted = sorted(responses, key=lambda x: x["created_at"])

        thread = {
            "agent_name": agent_name,
            "bot_comment_id": bot_comment_id,
            "bot_comment": bot_comment["body"],
            "bot_user": bot_comment["user_login"],
            "pr_url": bot_comment["pr_url"],
            "html_url": bot_comment["html_url"],
            "file_path": bot_comment.get("file_path"),
            "created_at": bot_comment["created_at"],
            "num_responses": len(responses_sorted),
            "response_thread": [
                {
                    "response_id": r["id"],
                    "in_reply_to_id": r["in_reply_to_id"],
                    "user": r["user_login"],
                    "user_type": r["user_type"],
                    "body": r["body"],
                    "created_at": r["created_at"],
                }
                for r in responses_sorted
            ],
        }

        review_threads_with_responses.append(thread)
        stats["with_responses"] += 1

    with open(output_file, "w") as f:
        for thread in review_threads_with_responses:
            f.write(json.dumps(thread) + "\n")

    return review_threads_with_responses, stats


if __name__ == "__main__":
    output_dir = os.path.join(
        os.path.dirname(__file__), "..", "data", "rq3_review_threads"
    )
    os.makedirs(output_dir, exist_ok=True)

    # Process each agent
    review_comments_dir = pathlib.Path(sampled_pr_review_comment_dir)

    all_stats = {}

    for bot_comments_file in review_comments_dir.iterdir():
        agent_name = bot_comments_file.stem
        file_extension = bot_comments_file.suffix

        # Skip non-jsonl files
        if file_extension != ".jsonl":
            continue

        print(f"\nProcessing {agent_name}...")

        # Load bot comments
        bot_comments = load_bot_comments(str(bot_comments_file))
        print(f"  Loaded {len(bot_comments)} bot comments")

        # Load response comments
        response_comments_file = os.path.join(
            sampled_pr_response_comments_dir, f"{agent_name}.jsonl"
        )
        responses_by_bot = load_response_comments(response_comments_file)
        total_responses = sum(len(responses) for responses in responses_by_bot.values())
        print(f"  Loaded {total_responses} response comments")

        # Create review threads
        output_file = os.path.join(output_dir, f"{agent_name}.jsonl")
        threads, stats = create_review_threads(
            agent_name,
            bot_comments,
            responses_by_bot,
            output_file,
        )

        all_stats[agent_name] = stats

        print(f"  Created {len(threads)} review threads (with responses)")
        print(f"    With responses: {stats['with_responses']}")
        print(f"    Without responses: {stats['without_responses']}")
        print(f"  Output: {output_file}")

    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    for agent_name, stats in all_stats.items():
        total = stats["total_bot_comments"]

        # Skip agents with no data
        if total == 0:
            print(f"{agent_name}: No data")
            continue

        with_resp = stats["with_responses"]
        without_resp = stats["without_responses"]

        print(f"{agent_name}:")
        print(f"  Total: {total}")
        print(f"  With responses: {with_resp} ({with_resp/total*100:.1f}%)")
        print(f"  Without responses: {without_resp} ({without_resp/total*100:.1f}%)")

    # Overall totals
    total_threads = sum(s["total_bot_comments"] for s in all_stats.values())
    total_with_responses = sum(s["with_responses"] for s in all_stats.values())
    total_without_responses = sum(s["without_responses"] for s in all_stats.values())

    print("\n" + "=" * 50)
    print(f"OVERALL TOTALS:")
    print(f"  Total threads: {total_threads}")
    print(f"  With responses: {total_with_responses} ({total_with_responses/total_threads*100:.1f}%)")
    print(f"  Without responses: {total_without_responses} ({total_without_responses/total_threads*100:.1f}%)")
