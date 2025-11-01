start:
	pipenv install --dev --quiet
	pipenv run jupyter notebook --notebook-dir .

collect:
	pipenv run python3 scripts/collect_pull_request_reviews.py

.PHONY: start
