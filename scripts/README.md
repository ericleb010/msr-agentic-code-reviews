# Scripts

## Data Collection Scripts

These scripts query the Github API using Python 3.14 and PyGithub to collect pull requests, reviews, review comments, post-review patches, and developer response comments. You will need a [fine-grained personal access token (PAT)](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#creating-a-fine-grained-personal-access-token) set as `GITHUB_API_TOKEN` in a `.env` file at the repo root (use the example one, `template.env`, as a template).

[Create a new fine-grained PAT](https://github.com/settings/personal-access-tokens) for "All repositories", adding the following Repository permissions:

- Pull requests (read-only)

You can run these scripts easily using the `make` targets, though you may be prompted to create empty folders:

| Script | Make Target | Description |
|---|---|---|
| [`collect_all_pull_request_reviews.py`](collect_all_pull_request_reviews.py) | `make collect_prs` | Searches GitHub for merged PRs reviewed by each agent and collects associated reviews. Paginates by date range to stay within the 1,000-result API limit. |
| [`collect_rq1_review_comparison.py`](collect_rq1_review_comparison.py) | `make collect_rq1` | For each sampled review, collects review comments with suggestion blocks and post-review patch files via the Compare API. |
| [`collect_rq2_response_comments.py`](collect_rq2_response_comments.py) | `make collect_rq2` | Collects developer response comments to rejected review suggestions. |
| [`prepare_rq3_semantic_classification_data.py`](prepare_rq3_semantic_classification_data.py) | `make prepare_rq3` | Reconstructs review threads by combining rejected bot comments with their chronologically ordered responses. |

## LLM Annotation

These scripts were run on a **separate Ubuntu 24.04 VM** and have their own dependencies (`ollama`), independent of the root `Pipfile`.

```bash
# Install the correct Python version (see: https://github.com/pyenv/pyenv)
curl -fsSL https://pyenv.run | bash
pyenv install 3.14 && pyenv global 3.14

# Install required packages
pip install ollama
```

### Clone Pair Annotation (RQ1)

[`annotate_rq1_clone_pairs.py`](annotate_rq1_clone_pairs.py) uses **Mistral:7B** via Ollama to detect whether a suggested code snippet matches the actual post-review patch (code clone detection).

```bash
ollama pull mistral:7b
python3 annotate_rq1_clone_pairs.py
```

**Run on:** NVIDIA RTX 2080 Super (8 GB VRAM), 48 GB RAM.

### Rejection Classification (RQ2)

[`classify_rq3_rejection_reasons.py`](classify_rq3_rejection_reasons.py) uses **Qwen3-30B-Instruct** via Ollama to classify developer rejection reasons into a nine-category taxonomy with few-shot prompting.

```bash
ollama pull qwen3:30b-instruct
python3 classify_rq3_rejection_reasons.py         # full run
python3 classify_rq3_rejection_reasons.py --test  # 20 samples per agent
```

**Run on:** NVIDIA RTX 4090 (24 GB VRAM).

## One-Off Maintenance Scripts

[`one-offs/`](one-offs/) contains data cleaning scripts used during development:

| Script | Purpose |
|---|---|
| [`cull_post_merge_reviews.py`](one-offs/cull_post_merge_reviews.py) | Removes reviews submitted after PR merge and PRs with no remaining reviews. |
| [`cull_empty_commit_patch_files.py`](one-offs/cull_empty_commit_patch_files.py) | Removes patch files with null patches and their associated review comments. |
| [`cull_empty_suggestions.py`](one-offs/cull_empty_suggestions.py) | Removes clone pairs where the suggestion block was empty. |
| [`match_suggestion_to_commit.py`](match_suggestion_to_commit.py) | Test script validating the diff analysis approach against manual examples. |

These scripts write to `*_new` files rather than overwriting originals.
