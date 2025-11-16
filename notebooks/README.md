# Agentic Code Review Analysis Pipeline

## Stratified Sampling Pipeline

Run notebooks in sequence:

1. **EDA & Sampling Strategy** [`01_eda_sampling_strategy.ipynb`](01_eda_sampling_strategy.ipynb)

    - Analyzes temporal review distributions per agent
    - Identifies active periods for each agent
    - Assesses author availability within active periods
    - Determines optimal sample sizes and sampling strategy
    - **Outputs:** `../data/pull_request_reviews_sampled/sampling_config.json`

2. **Execute Sampling** [`02_sample_reviews.ipynb`](02_sample_reviews.ipynb)

    - Loads configuration from notebook 1
    - Executes stratified random sampling with author uniqueness
    - Validates sample quality (temporal distribution, duplicates, etc.)
    - Generates comparison visualizations
    - **Outputs:**
        - `../data/pull_request_reviews_sampled/sampling_summary.json`
        - `../data/pull_request_reviews_sampled/{agent}.jsonl`
