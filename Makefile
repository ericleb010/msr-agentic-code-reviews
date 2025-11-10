init:
	pipenv install --dev --quiet

start:
	make init
	pipenv run jupyter notebook --notebook-dir .

collect_prs: data/pull_requests.zip data/pull_request_reviews.zip
	make init
	pipenv run python3 scripts/collect_all_pull_request_reviews.py

collect_rq1: data/rq1_review_comments_sampled.zip data/rq1_review_commits_sampled.zip
	make init
	pipenv run python3 scripts/collect_rq1_review_comparison.py

collect_rq2: data/rq2_response_comments_sampled.zip
	make init
	pipenv run python3 scripts/collect_rq2_response_comments.py

.PHONY: init start collect_prs collect_pr_review_comments
