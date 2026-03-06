# Data

All datasets are stored as ZIP archives containing JSONL files, partitioned by code review agent (e.g., `coderabbitai.jsonl`). All archives are tracked using [Git LFS](https://git-lfs.com/) - run `git lfs pull` after cloning to download them.

## Datasets

| Archive | Description | Pipeline Stage |
|---|---|---|
| `pull_requests.zip` | Merged PRs reviewed by each agent (*n*=117,281) | Collection |
| `pull_request_reviews.zip` | Code reviews associated with collected PRs (*n*=264,195) | Collection |
| `pull_request_reviews_sampled.zip` | Stratified sample of reviews with global author uniqueness (*n*=59,417), plus `sampling_config.json` and `sampling_summary.json` | Sampling |
| `rq1_review_comments_sampled.zip` | Review comments containing suggestion blocks, extracted from sampled reviews (*n*=24,330) | RQ1 |
| `rq1_review_commits_sampled.zip` | Post-review patch files for files referenced in review comments (*n*=13,414) | RQ1 |
| `rq1_clone_pairs.zip` | Code snippet pairs (suggested vs. actual patch) produced by diff analysis | RQ1 |
| `rq1_clone_pairs_annotated.zip` | Clone pairs annotated with `is_clone` and `reason` by Mistral:7B | RQ1 |
| `rq2_response_comments_sampled.zip` | Developer response comments to rejected review suggestions (*n*=1,736) | RQ2 |
| `rq3_review_threads.zip` | Reconstructed review threads combining rejected bot comments with developer responses (*n*=1,179 threads with responses) | RQ2 |
| `rq3_classified_temp0-1.zip` | Rejection reason classifications by Qwen3-30B (temp=0.1, used in paper) | RQ2 |
| `rq3_classified_temp0-7.zip` | Rejection reason classifications by Qwen3-30B (temp=0.7, for comparison) | RQ2 |

See the [note on naming](../README.md#note-on-naming) for why some RQ2-related files use `rq3` in their names.

## Regenerating Data

To regenerate collected data from the GitHub API, see the [`scripts/`](../scripts/) directory. To regenerate sampled and analyzed data, run the notebooks in [`notebooks/`](../notebooks/) in order.
