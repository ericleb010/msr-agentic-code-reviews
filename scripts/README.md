# Scripts

These scripts hit the Github API using Python 3.14. You will need a [personal access token (PAT)](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#creating-a-fine-grained-personal-access-token) `GITHUB_API_TOKEN` set in a `.env` file at the base of this repo. (Use the example one as a template.)

[Create a new fine-grained token](https://github.com/settings/personal-access-tokens) for "All repositories", adding the following Repository permissions:

- Pull requests (read-only)

You can run these easily using the `collect` make targets. You may be prompted to create empty folders though.