import io
import json
import math
import ollama
import os
import pathlib
from string import Template
import time

prompt_template = Template("""
Please provide a detailed reasoning process for detecting code clones in the following two partial code snippets.
Based on your analysis, respond with "true" if the code snippets are clones or "false" if they are not.
```
${suggested_lines_str}
```
```
${actual_lines_str}
```
""")

# ======================================================================= #
# This was run on a separate Ubuntu VM, and so is isolated from common.py #
# ======================================================================= #

# Keep naming consistent with common.py
clone_pairs_dir_path = pathlib.Path("rq1_clone_pairs")
clone_pairs_annotated_dir_path = pathlib.Path("rq1_clone_pairs_annotated")

def annotate_clone_pairs(
    agent_name: str,
    pair_count: int,
    pairs_file: io.FileIO,
    pairs_annotated_file: io.FileIO,
):
    pairs_annotated = 0
    log_count = 0
    number_of_logs = 10
    progress_log_spacing = pair_count / number_of_logs
    start = time.time()

    print(f"Asking LLM for annotations on {agent_name} clones")

    for clone_pair_json_str in pairs_file:
        pairs_annotated += 1

        # Report percentage at regular intervals
        if pairs_annotated >= math.ceil((log_count + 1) * progress_log_spacing):
            log_count += 1
            print(f"Progress report: {round(log_count * (100 / number_of_logs))}%")

        clone_pair_json = json.loads(clone_pair_json_str)
        
        if len(clone_pair_json["comparison"]["actual_lines"]) > 0:
            suggested_lines_str = '\n'.join(clone_pair_json["comparison"]["suggested_lines"])
            actual_lines_str = '\n'.join(clone_pair_json["comparison"]["actual_lines"])

            prompt = prompt_template.substitute({
                "suggested_lines_str": suggested_lines_str,
                "actual_lines_str": actual_lines_str,
            })

            try:
                generate_response_json_str = ollama.generate(
                    model="mistral",
                    prompt=prompt,
                    stream=False,
                    format={
                        "type": "object",
                        "properties": {
                            "is_clone": {"type": "boolean"},
                            "reason": {"type": "string"}
                        },
                        "required": ["is_clone", "reason"],
                    },
                    options=ollama.Options(
                        temperature=0,
                    ),
                ).response

                generate_response_json = json.loads(generate_response_json_str)
                clone_pair_json["is_clone"] = generate_response_json["is_clone"]
                clone_pair_json["reason"] = generate_response_json["reason"]
            except Exception as e:
                print(f"Failed to annotate review comment ID {clone_pair_json["review_comment_id"]}: {e}")
                continue
        else:
            clone_pair_json["is_clone"] = False
            clone_pair_json["reason"] = "Final patch had nothing to compare to"

        json.dump(clone_pair_json, pairs_annotated_file)
        pairs_annotated_file.write('\n')

    end = time.time()
    print(f"Got annotations for {agent_name} in {math.floor(end - start)} seconds")

if not os.path.isdir(clone_pairs_dir_path):
    print(f"directory {clone_pairs_dir_path} is not present, or is zipped")
    exit(1)

for clone_pairs_file_path in clone_pairs_dir_path.iterdir():
    agent_name = clone_pairs_file_path.stem
    file_extension = clone_pairs_file_path.suffix

    # Skip other files in the archive
    if file_extension != ".jsonl":
        continue

    pair_count = 0
    with open(clone_pairs_file_path, "rb") as f:
        pair_count = sum(1 for _ in f)

    with (
        open(clone_pairs_file_path, "r") as pairs_file,
        open(os.path.join(clone_pairs_annotated_dir_path, f"{agent_name}.jsonl"), "w") as pairs_annotated_file,
    ):
        annotate_clone_pairs(
            agent_name,
            pair_count,
            pairs_file,
            pairs_annotated_file,
        )
