python := env_var_or_default("PYTHON", "python3")

[private]
default:
    @just --list --unsorted

[group('check')]
[doc('Run the tests')]
test:
    {{python}} -m pytest

[group('git')]
[doc('Check commits on this branch: Conventional Commits, DCO sign-off, no AI attribution')]
commits base="origin/main":
    committed --no-merge-commit {{base}}..HEAD
    scripts/check-commits.sh {{base}} HEAD
