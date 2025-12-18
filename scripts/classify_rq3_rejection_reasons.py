import io
import json
import ollama
import os
import pathlib
import sys
from string import Template
import time
from collections import Counter

TEST_MODE = "--test" in sys.argv
SAMPLE_PER_AGENT = 20 if TEST_MODE else None

VALID_CATEGORIES = [
    "functional_correctness",
    "false_positive",
    "incomplete_solution",
    "context_missing",
    "low_value",
    "style_preference",
    "handled_separately",
    "no_explanation",
    "other",
]

few_shot_examples = """
Examples:

BOT SUGGESTION: Add bounds checking here to prevent array overflow
REVIEW THREAD:
[2024-01-15T11:00] dev_bob: This causes performance regression in our hot path
---
[2024-01-15T11:05] dev_carol: Confirmed, adds 50ms latency per request
Category: functional_correctness
Reason: Bot suggestion introduces unacceptable performance degradation

BOT SUGGESTION: Add synchronization lock for this shared resource
REVIEW THREAD:
[2024-01-15T10:30] dev_alice: This creates race condition in our multi-threaded environment
---
[2024-01-15T10:35] dev_dan: Deadlock confirmed in load testing
Category: functional_correctness
Reason: Bot suggestion causes concurrency issues and deadlocks

BOT SUGGESTION: This function is unused and should be removed
REVIEW THREAD:
[2024-01-15T11:20] dev_dan: It's called from another module
---
[2024-01-15T11:22] dev_sandra: Yeah false alarm
Category: false_positive
Reason: Bot incorrectly identified function as unused

BOT SUGGESTION: Add input sanitization to prevent XSS attacks
REVIEW THREAD:
[2024-01-15T13:00] dev_emma: Not a security issue, values are already sanitized upstream
Category: false_positive
Reason: Bot doesn't detect that input is already sanitized

BOT SUGGESTION: Use async/await pattern here for better performance
REVIEW THREAD:
[2024-01-15T14:15] dev_frank: Doesn't work with our message queue architecture
Category: context_missing
Reason: Bot doesn't understand project's message queue setup

BOT SUGGESTION: Use dependency injection here instead of direct instantiation
REVIEW THREAD:
[2024-01-15T15:00] dev_grace: We use manual wiring in this legacy module, DI would require full refactor
Category: context_missing
Reason: Bot doesn't understand legacy module constraints

BOT SUGGESTION: Add try-catch block for this API call
REVIEW THREAD:
[2024-01-15T16:00] dev_jack: Only fixes the symptom, root cause is in the auth service
---
[2024-01-15T16:05] dev_kate: Need comprehensive fix across authentication flow
Category: incomplete_solution
Reason: Bot addresses surface issue but misses underlying problem

BOT SUGGESTION: Cache this database query result
REVIEW THREAD:
[2024-01-15T17:00] dev_leo: This only caches one query, doesn't address the N+1 problem across the module
Category: incomplete_solution
Reason: Bot's optimization is partial and misses the broader performance issue

BOT SUGGESTION: Extract this 3-line block into a helper function
REVIEW THREAD:
[2024-01-15T19:00] dev_nick: Over-engineering for such a small block, adds unnecessary abstraction
Category: low_value
Reason: Refactoring adds complexity without meaningful benefit

BOT SUGGESTION: Use const instead of let for this variable
REVIEW THREAD:
[2024-01-15T18:00] dev_jack: Saves 2ms but adds complexity, not worth it for this use case
Category: low_value
Reason: Optimization is trivial and doesn't justify the change

BOT SUGGESTION: Use camelCase for this method name
REVIEW THREAD:
[2024-01-15T20:00] dev_leo: We use snake_case for private methods per our style guide
Category: style_preference
Reason: Conflicts with established team conventions

BOT SUGGESTION: Add JSDoc comments to this function
REVIEW THREAD:
[2024-01-15T21:00] dev_maria: We use TypeScript types instead of JSDoc per team decision
Category: style_preference
Reason: Team prefers different documentation approach

BOT SUGGESTION: Fix potential SQL injection vulnerability here
REVIEW THREAD:
[2024-01-15T22:00] dev_nick: Good catch, creating separate issue #1234 to handle this
Category: handled_separately
Reason: Valid issue but will be addressed in separate PR/issue

BOT SUGGESTION: Memory leak when connection pool is exhausted
REVIEW THREAD:
[2024-01-15T23:00] dev_olivia: 8a3f9b2
---
[2024-01-15T23:05] dev_peter: 4d7e1c9
Category: handled_separately
Reason: Issue addressed in separate commits referenced by hash

BOT SUGGESTION: Add space after comma in function arguments
REVIEW THREAD:
[2025-09-11T08:29] dev_josh: @ichAB ，这里的版本改为 `0.4.2`，和 BUCK 文件保持一致
Category: no_explanation
Reason: Developer discussed unrelated changes without addressing bot's suggestion

BOT SUGGESTION: Remove trailing whitespace
REVIEW THREAD:
[2024-02-01T14:00] dev_user: Merged main branch, resolving conflicts
Category: no_explanation
Reason: Developer's response doesn't explain why bot's suggestion was rejected
"""

prompt_template = Template("""
You are analyzing why developers rejected an automated bot's code review suggestion.

FILE: ${file_path}

BOT SUGGESTION:
${bot_comment}

REVIEW THREAD (explaining rejection):
${response_thread}

${few_shot_examples}

Classify the PRIMARY rejection reason into ONE category:
- functional_correctness: Bot suggestion introduces bugs, breaks existing logic, causes errors, or degrades performance
- false_positive: Bot flagged a non-issue, incorrect detection
- incomplete_solution: Bot suggestion only partially addresses issue or misses edge cases and root causes
- context_missing: Bot missed project-specific requirements or architectural patterns, lacks domain knowledge 
- low_value: Bot suggestion is technically correct but trivial, not worth the effort
- style_preference: Bot suggestion conflicts with team conventions, style guides, or documentation practices
- handled_separately: Bot identified a legitimate issue, but it will be addressed outside this PR (e.g., separate issue or commit, or needs more consideration)
- no_explanation: Developer's response doesn't address or explain rejection of bot's suggestion; they discuss unrelated changes or ignore the bot
- other: None of the above categories fit

Provide the category and a brief reason (one sentence).
"""
)

# ======================================================================= #
# This was run on a separate Ubuntu VM, and so is isolated from common.py #
# ======================================================================= #

# Keep naming consistent with common.py
rq3_review_threads_dir_path = pathlib.Path("rq3_review_threads")
rq3_classified_dir_path = pathlib.Path("rq3_classified")


def format_response_thread(response_thread: list) -> str:
    if not response_thread:
        return "[No explicit responses]"

    return "\n---\n".join(
        [
            f"[{r['created_at']}] {r['user']}: {r['body'].strip()}"
            for r in response_thread
        ]
    )


def classify_with_retry(prompt, max_retries=3):
    format_schema = {
        "type": "object",
        "properties": {
            "category": {"type": "string", "enum": VALID_CATEGORIES},
            "reason": {"type": "string"},
        },
        "required": ["category", "reason"],
    }

    for attempt in range(max_retries):
        try:
            response = ollama.generate(
                model="qwen3:30b-instruct",
                prompt=prompt,
                stream=False,
                format=format_schema,
                options=ollama.Options(
                    temperature=0.7, 
                    top_p=0.8, 
                    top_k=20, 
                    min_p=0,
                ),
            ).response

            result = json.loads(response)

            if result["category"] not in VALID_CATEGORIES:
                print(f"Invalid category despite schema: {result['category']}")
                if attempt < max_retries - 1:
                    continue
                result["category"] = "other"

            return result

        except json.JSONDecodeError as e:
            print(f"JSON decode error (attempt {attempt + 1}): {e}")
            if attempt < max_retries - 1:
                time.sleep(1)
                continue

        except Exception as e:
            print(f"Classification error (attempt {attempt + 1}): {e}")
            if attempt < max_retries - 1:
                time.sleep(2)
                continue

    # Failed after all retries
    return {
        "category": "classification_failed",
        "reason": f"Failed after {max_retries} attempts",
    }


def classify_rejection_reasons(
    agent_name: str,
    thread_count: int,
    threads_file: io.FileIO,
    classified_file: io.FileIO,
):
    start = time.time()
    mode = "TEST MODE" if TEST_MODE else "FULL RUN"

    print(f"\n[{mode}] Classifying {agent_name}")
    print(f"Total threads: {thread_count}")
    print("-" * 60)

    for i, thread_json_str in enumerate(threads_file, 1):
        thread_json = json.loads(thread_json_str)

        # Format the response thread
        response_thread_str = format_response_thread(thread_json["response_thread"])

        # Create prompt
        prompt = prompt_template.substitute(
            {
                "bot_user": thread_json["bot_user"],
                "file_path": thread_json.get("file_path", "N/A"),
                "bot_comment": thread_json["bot_comment"],
                "response_thread": response_thread_str,
                "few_shot_examples": few_shot_examples,
            }
        )

        # Classify
        result = classify_with_retry(prompt)

        thread_json["rejection_category"] = result["category"]
        thread_json["classification_reason"] = result["reason"]

        # Write result
        json.dump(thread_json, classified_file)
        classified_file.write("\n")

        # Progress logging (every 10%)
        if i % max(1, thread_count // 10) == 0 or i == thread_count:
            elapsed = time.time() - start
            rate = i / elapsed if elapsed > 0 else 0
            remaining = (thread_count - i) / rate if rate > 0 else 0
            pct = (i / thread_count) * 100
            print(
                f"Progress: {pct:5.1f}% ({i:4d}/{thread_count}) | "
                f"Rate: {rate:5.2f}/s | ETA: {int(remaining//60):2d}m {int(remaining%60):02d}s"
            )

        if TEST_MODE and i >= SAMPLE_PER_AGENT:
            print(f"\n[TEST MODE] Stopped after {SAMPLE_PER_AGENT} samples")
            break

    elapsed = time.time() - start
    print(f"\nClassified {agent_name} in {elapsed:.0f}s ({int(elapsed//60)}m {int(elapsed%60)}s)")


def validate_results(classified_file_path):
    categories = []

    with open(classified_file_path, "r") as f:
        for line in f:
            data = json.loads(line)
            categories.append(data.get("rejection_category"))

    dist = Counter(categories)
    total = len(categories)

    print("\nClassification Distribution:")
    for cat in VALID_CATEGORIES + ["classification_failed"]:
        count = dist.get(cat, 0)
        if count > 0:
            print(f"  {cat:25s}: {count:4d} ({count/total*100:5.1f}%)")

    # Warnings and insights
    other_pct = dist.get("other", 0) / total * 100 if total > 0 else 0

    if other_pct > 10:
        print(f"\nWARNING: {other_pct:.1f}% classified as 'other'")
        print("   -> Consider reviewing 'other' cases for patterns")
    elif other_pct > 0:
        print(f"\n'other' category: {other_pct:.1f}% (within acceptable range)")

    handled_sep_pct = (
        dist.get("handled_separately", 0) / total * 100 if total > 0 else 0
    )
    if handled_sep_pct > 0:
        print(f"Handled separately: {handled_sep_pct:.1f}% (legitimate but deferred issues)")

    no_explain_pct = dist.get("no_explanation", 0) / total * 100 if total > 0 else 0
    if no_explain_pct > 0:
        print(f"No explanation: {no_explain_pct:.1f}% (devs didn't address bot's suggestion)")

    if dist.get("classification_failed", 0) > 0:
        print(f"\nWARNING: {dist['classification_failed']} failed classifications")


if __name__ == "__main__":
    if not os.path.isdir(rq3_review_threads_dir_path):
        print(f"ERROR: directory {rq3_review_threads_dir_path} not found")
        exit(1)

    os.makedirs(rq3_classified_dir_path, exist_ok=True)

    for threads_file_path in rq3_review_threads_dir_path.iterdir():
        agent_name = threads_file_path.stem

        if threads_file_path.suffix != ".jsonl":
            continue

        # Count threads
        with open(threads_file_path, "rb") as f:
            thread_count = sum(1 for _ in f)

        if thread_count == 0:
            print(f"Skipping {agent_name}: no threads")
            continue

        print(f"\n{'='*60}")
        print(f"Agent: {agent_name}")
        print(f"{'='*60}")

        classified_file_path = os.path.join(
            rq3_classified_dir_path, f"{agent_name}.jsonl"
        )

        with (
            open(threads_file_path, "r", encoding="utf-8") as threads_file,
            open(classified_file_path, "w", encoding="utf-8") as classified_file,
        ):
            classify_rejection_reasons(
                agent_name, thread_count, threads_file, classified_file
            )

        validate_results(classified_file_path)

    print("\n" + "=" * 60)
    print("All agents processed :)")
    print(f"Results: {rq3_classified_dir_path}/")
    print("=" * 60)
