start:
	pipenv install --dev --quiet
	pipenv run jupyter notebook --notebook-dir .

.PHONY: start
