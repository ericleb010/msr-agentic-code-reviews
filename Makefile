init:
	pipenv install --dev --quiet

start:
	make init
	pipenv run jupyter notebook --notebook-dir .

collect_prs:
	make init
	pipenv run python3 scripts/collect_all_pull_request_reviews.py

collect_rq1:
	make init
	pipenv run python3 scripts/collect_rq1_review_comparison.py

collect_rq2:
	make init
	pipenv run python3 scripts/collect_rq2_response_comments.py

prepare_rq3:
	make init
	pipenv run python3 scripts/prepare_rq3_semantic_classification_data.py

.PHONY: init start collect_prs collect_rq1 collect_rq2 prepare_rq3
