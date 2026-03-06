# msr-agentic-code-reviews

Replication package for "Why Developers Reject Agentic Code Reviews: An Empirical Study of Code Review Agents on GitHub", submitted to ICSME 2026.

We analyze **264,195 reviews** from seven major AI code review agents across **117,281 pull requests** between April and November 2025, measuring acceptance rates (RQ1) and classifying rejection reasons (RQ2).

## Note on Naming

The codebase was developed with three research questions. The paper was later consolidated to two. The codebase's `rq1` maps to the paper's **RQ1** (acceptance rates). The codebase's `rq2` (response comment collection) and `rq3` (semantic classification) both map to the paper's **RQ2** (rejection reasons).

## Repo Structure

```
├── data/                  # Datasets (JSONL in ZIP archives, stored via Git LFS)
├── notebooks/             # Analysis pipeline (EDA, sampling, diff analysis, results)
├── scripts/               # Data collection and LLM annotation scripts
├── Makefile               # Convenience targets for running pipelines
├── Pipfile                # Python dependencies
└── template.env           # Environment variable template
```

See the README in each subdirectory for details.

## Setup

Requires Python 3.14, [pipenv](https://pipenv.pypa.io/), and [Git LFS](https://git-lfs.com/).

```bash
git lfs pull          # download datasets
pip install --user pipenv
make init             # install Python dependencies
```

## Reproducing Results

Run `make start` to launch Jupyter, then run notebooks in [`notebooks/`](notebooks/) in order (00 through 05). Notebooks 04 and 05 produce the RQ1 and RQ2 results reported in the paper.

To re-collect data from the GitHub API, copy [`template.env`](template.env) to `.env`, add a [fine-grained personal access token](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#creating-a-fine-grained-personal-access-token) with read-only Pull Request permissions on all repositories, and use the `make collect_*` targets. See [`scripts/README.md`](scripts/README.md) for details, including LLM annotation setup.
