# Analysis Notebooks

Jupyter notebooks for the full analysis pipeline, from exploratory data analysis through to results for RQ1 (acceptance rates) and RQ2 (rejection reasons). Run with `make start` from the repo root. Notebooks should be run in order - later ones depend on earlier outputs.

1. [**`00_other_plots.ipynb`**](00_other_plots.ipynb) - Standalone plots (e.g., agent popularity over time).
2. [**`01_eda_sampling_strategy.ipynb`**](01_eda_sampling_strategy.ipynb) - EDA, active period identification, author availability assessment, sample size determination. Outputs `sampling_config.json`.
3. [**`02_sample_reviews.ipynb`**](02_sample_reviews.ipynb) - Stratified sampling with author uniqueness. Outputs sampled review JSONL files and `sampling_summary.json`.
4. [**`03_compare_suggestions_to_patches.ipynb`**](03_compare_suggestions_to_patches.ipynb) - Diff analysis comparing suggestion blocks to post-review patches, producing candidate clone pairs.
5. [**`04_annotation_analysis.ipynb`**](04_annotation_analysis.ipynb) - Acceptance rates from annotated clone pairs with cluster-adjusted CIs (**RQ1 results**).
6. [**`05_rejection_analysis.ipynb`**](05_rejection_analysis.ipynb) - Rejection category distributions across agents (**RQ2 results**).

## Config

Shared settings (agent names, data paths, random seed) are in [`config.py`](config.py). [`sampling_utils.py`](sampling_utils.py) contains the core sampling logic, including global and per-agent author uniqueness strategies, validation functions, and I/O auxiliaries. If you modify either, restart the Jupyter kernel before re-running notebooks (Jupyter caches imported modules).
