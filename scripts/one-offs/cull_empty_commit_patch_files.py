from datetime import datetime
import io
import json
import pathlib
from typing import Dict, List, Any

from common import *

def cull_empty_commit_patches(
    agent_app_name: str,
    review_commit_file: io.FileIO,
    review_commit_file_new: io.FileIO,
) -> Dict[int, List[str]]:
    print(f"culling empty {agent_app_name} patches")

    original_patches_count = 0
    new_patches_count = 0

    unavailable_files_by_review_id = {}

    for review_commit in review_commit_file:
        original_patches_count += 1

        r = json.loads(review_commit)
        review_id = r["review_id"]

        if r["patch"] is not None:
            new_patches_count += 1

            json.dump(r, review_commit_file_new)
            review_commit_file_new.write('\n')

        else:
            unavailable_files = unavailable_files_by_review_id.get(review_id, [])
            unavailable_files.append(r["file_path"])
            unavailable_files_by_review_id[review_id] = unavailable_files

    print(f"done {agent_app_name} commits -- originally {original_patches_count}, now {new_patches_count}, culled {original_patches_count - new_patches_count}")

    return unavailable_files_by_review_id

def cull_unavailable_comments(
    agent_app_name: str,
    unavailable_files_by_review_id: Dict[int, List[str]],
    review_comment_file: io.FileIO,
    review_comment_file_new: io.FileIO,
):
    print(f"culling {agent_app_name} review comments with no associated files")

    original_comment_count = 0
    new_comment_count = 0

    for comment_json in review_comment_file:
        original_comment_count += 1

        comment = json.loads(comment_json)
        review_id = comment["review_id"]
        unavailable_files = unavailable_files_by_review_id.get(review_id, [])
        
        file_seen = False
        for unavailable_file in unavailable_files:
            if unavailable_file == comment["file_path"]:
                file_seen = True
                break
        
        if not file_seen:
            new_comment_count += 1

            json.dump(comment, review_comment_file_new)
            review_comment_file_new.write('\n')

    print(f"done {agent_app_name} comments -- originally {original_comment_count}, now {new_comment_count}, culled {original_comment_count - new_comment_count}")

if __name__ == '__main__':
    sampled_pr_review_comment_dir_path = pathlib.Path(sampled_pr_review_comment_dir)
    if not os.path.isdir(sampled_pr_review_comment_dir_path):
        print(f"directory {sampled_pr_review_comment_dir_path} is not present, or is still zipped")
        exit(1)

    sampled_pr_review_commit_dir_path = pathlib.Path(sampled_pr_review_commit_dir)
    if not os.path.isdir(sampled_pr_review_commit_dir_path):
        print(f"directory {sampled_pr_review_commit_dir_path} is not present, or is still zipped")
        exit(1)

    for sampled_pr_review_comment_file_path in sampled_pr_review_comment_dir_path.iterdir():
        sampled_pr_review_commit_file_path = os.path.join(sampled_pr_review_commit_dir, sampled_pr_review_comment_file_path.name)

        with (
            open(sampled_pr_review_commit_file_path, "r") as review_commit_file,
            open(f"{sampled_pr_review_commit_file_path}_new", "w") as review_commit_file_new,
        ):
            unavailable_files_by_review_id = cull_empty_commit_patches(
                sampled_pr_review_comment_file_path.stem,
                review_commit_file, 
                review_commit_file_new,
            )

        with (
            open(sampled_pr_review_comment_file_path, "r") as review_comment_file,
            open(f"{sampled_pr_review_comment_file_path}_new", "w") as review_comment_file_new,
        ):
            cull_unavailable_comments(
                sampled_pr_review_comment_file_path.stem,
                unavailable_files_by_review_id,
                review_comment_file,
                review_comment_file_new
            )