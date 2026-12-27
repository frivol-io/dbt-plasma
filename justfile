python := env_var_or_default("PYTHON", "python3")

default:
    @just --list

# Run the tests
test:
    {{python}} -m pytest

# Check commit messages: Conventional Commits, DCO sign-off, no AI attribution
commits base="origin/main":
    committed --no-merge-commit {{base}}..HEAD
    scripts/check-commits.sh {{base}} HEAD
