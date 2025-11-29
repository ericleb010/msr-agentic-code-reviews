# Scripts

## `collect` scripts

These scripts hit the Github API using Python 3.14. You will need a [personal access token (PAT)](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#creating-a-fine-grained-personal-access-token) `GITHUB_API_TOKEN` set in a `.env` file at the base of this repo. (Use the example one as a template.)

[Create a new fine-grained token](https://github.com/settings/personal-access-tokens) for "All repositories", adding the following Repository permissions:

- Pull requests (read-only)

You can run these easily using the `collect` make targets. You may be prompted to create empty folders though.

## `annotate_clone_pairs` script

You'll need Ollama running on the machine. We created a separate Ubuntu 24.04 VM for this part of the script, so the `Pipfile` in the parent directory does not apply.

```bash
# Install the correct Python version (see: https://github.com/pyenv/pyenv)
curl -fsSL https://pyenv.run | bash
pyenv install 3.14 && pyenv global 3.14

# Install required packages
pip install ollama

# Install mistral:7b
ollama pull mistral:7b

# Assuming that `annotate_clone_pairs.py` and the `rq1_clone_pairs` data folder is in the current working directory:
nohup python3 -u ./annotate_clone_pairs.py > pair-annotation-job.log 2>&1 &
```