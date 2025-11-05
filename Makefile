init:
	pipenv install --dev --quiet

start:
	make init
	pipenv run jupyter notebook --notebook-dir .

collect_prs: data/pull_requests.zip data/pull_request_reviews.zip
	make init
	pipenv run python3 scripts/collect_pull_request_reviews.py

collect_pr_review_comments: data/pr_review_comments_sampled.zip
	make init
	pipenv run python3 scripts/collect_pr_review_comments.py

.PHONY: init start collect_prs collect_pr_review_comments
