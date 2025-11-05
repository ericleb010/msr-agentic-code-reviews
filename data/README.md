# Data

All ZIP files contain JSONL files, partitioned by AI agent. You can run a new data collection script by executing the appropriate `make` target. You'll need to ensure there is no `.zip` file in the way first though.

All data is currently stored using [Git LFS](https://git-lfs.com/), so pushing any changes to these files will require its installation.

## TODO:

* [ ] Still seeing some reviews in `pull_request_reviews` that were submitted after merging the PR. I changed the collection script retroactively to check for cases where the review `submitted_at` is greater than the PR `merged_at`, but we need to go through the JSONL files to prune these cases.
* [ ] Need to sample reviews from `pull_request_reviews` and place them in `pull_request_reviews_sampled`.
