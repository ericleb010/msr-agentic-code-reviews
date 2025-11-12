from datetime import datetime
import io
import json
import pathlib
from typing import Dict, Any

from common import *

def cull_post_merge_reviews(
    agent_app_name: str,
    pr_file: io.FileIO,
    review_file: io.FileIO,
    review_file_new: io.FileIO,
):
    print(f"loading {agent_app_name} prs")

    prs_by_id: Dict[int, Any] = dict()
    for pr_json in pr_file:
        pr = json.loads(pr_json)
        prs_by_id[pr["id"]] = pr

    print(f"culling {agent_app_name} reviews")

    original_review_count = 0
    new_review_count = 0

    for review_json in review_file:
        original_review_count += 1

        r = json.loads(review_json)
        pr = prs_by_id[r["pr_id"]]

        if datetime.fromisoformat(r["submitted_at"]) < datetime.fromisoformat(pr["merged_at"]):
            new_review_count += 1

            json.dump(r, review_file_new)
            review_file_new.write('\n')
            
        elif original_review_count % 100 == 0:
            print(f"\tsample review to cull: {r['html_url']}")

    print(f"done {agent_app_name} reviews -- originally {original_review_count}, now {new_review_count}, culled {original_review_count - new_review_count}")

def cull_empty_prs(
    agent_app_name: str,
    pr_file: io.FileIO,
    pr_file_new: io.FileIO,
    review_file_new: io.FileIO,
):
    print(f"loading {agent_app_name} new reviews")

    seen_pr_ids = set()
    for review_json in review_file_new:
        review = json.loads(review_json)
        seen_pr_ids.add(review["pr_id"])

    print(f"culling {agent_app_name} new PRs")

    original_pr_count = 0
    new_pr_count = 0

    for pr_json in pr_file:
        original_pr_count += 1

        pr = json.loads(pr_json)
        if pr["id"] in seen_pr_ids:
            new_pr_count += 1

            json.dump(pr, pr_file_new)
            pr_file_new.write('\n')

        elif original_pr_count % 100 == 0:
            print(f"\tsample PR to cull: {pr['html_url']}")


    print(f"done {agent_app_name} PRs -- originally {original_pr_count}, now {new_pr_count}, culled {original_pr_count - new_pr_count}")

if __name__ == '__main__':
    pr_dir_path = pathlib.Path(pr_dir)
    if not os.path.isdir(pr_dir_path):
        print(f"directory {pr_dir_path} is not present, or is still zipped")
        exit(1)

    pr_review_dir_path = pathlib.Path(pr_review_dir)
    if not os.path.isdir(pr_review_dir_path):
        print(f"directory {pr_review_dir_path} is not present, or is still zipped")
        exit(1)

    for pr_file_path in pr_dir_path.iterdir():
        pr_review_file_path = os.path.join(pr_review_dir, pr_file_path.name)

        with (
            open(pr_file_path, "r") as pr_file,
            open(pr_review_file_path, "r") as review_file,
            open(f"{pr_review_file_path}_new", "w") as review_file_new,
        ):
            cull_post_merge_reviews(
                pr_file_path.stem,
                pr_file,
                review_file, 
                review_file_new,
            )

        with (
            open(pr_file_path, "r") as pr_file,
            open(pr_review_file_path + "_new", "r") as review_file_new,
            open(f"{pr_file_path}_new", "w") as pr_file_new,
        ):
            cull_empty_prs(
                pr_file_path.stem,
                pr_file,
                pr_file_new,
                review_file_new
            )