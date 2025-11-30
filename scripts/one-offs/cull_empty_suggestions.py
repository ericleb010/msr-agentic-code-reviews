from datetime import datetime
import io
import json
import pathlib
from typing import Dict, Any

from common import *

def cull_empty_clone_pairs(
    clone_pair_file: io.FileIO,
    clone_pair_file_new: io.FileIO,
):
    original_clone_pair_count = 0
    new_clone_pair_count = 0

    for clone_pair_json in clone_pair_file:
        original_clone_pair_count += 1

        p = json.loads(clone_pair_json)
        lines = p["comparison"]["suggested_lines"]
        if len(lines) != 1 or lines[0] != "":
            new_clone_pair_count += 1

            json.dump(p, clone_pair_file_new)
            clone_pair_file_new.write('\n')

    print(f"-- originally {original_clone_pair_count}, now {new_clone_pair_count}, culled {original_clone_pair_count - new_clone_pair_count}")

if __name__ == '__main__':
    clone_pairs_dir_path = pathlib.Path(clone_pairs_dir)
    if not os.path.isdir(clone_pairs_dir_path):
        print(f"directory {clone_pairs_dir_path} is not present, or is still zipped")
        exit(1)

    clone_pairs_annotated_dir_path = pathlib.Path(clone_pairs_annotated_dir)
    if not os.path.isdir(clone_pairs_annotated_dir_path):
        print(f"directory {clone_pairs_annotated_dir_path} is not present, or is still zipped")
        exit(1)

    for clone_pairs_file_path in clone_pairs_dir_path.iterdir():
        clone_pairs_annotated_file_path = os.path.join(clone_pairs_annotated_dir_path, clone_pairs_file_path.name)

        with (
            open(clone_pairs_file_path, "r") as clone_pairs_file,
            open(f"{clone_pairs_file_path}_new", "w") as clone_pairs_file_new,
        ):
            print(f"culling {clone_pairs_file_path.stem} clone pairs")

            cull_empty_clone_pairs(
                clone_pairs_file, 
                clone_pairs_file_new,
            )

        with (
            open(clone_pairs_annotated_file_path, "r") as clone_pairs_annotated_file,
            open(f"{clone_pairs_annotated_file_path}_new", "w") as clone_pairs_annotated_file_new,
        ):
            print(f"culling {clone_pairs_file_path.stem} annotated clone pairs")
            
            cull_empty_clone_pairs(
                clone_pairs_annotated_file, 
                clone_pairs_annotated_file_new,
            )