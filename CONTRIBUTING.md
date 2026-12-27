# Contributing

## Make a change

1. Pick an [open issue](https://github.com/frivol-io/dbt-plasma/issues) and comment that you are
   working on it. Skip issues with an `agent:` label: they are for coding agents. If there is
   no issue for your idea, open one first.
2. Create a branch from `main`, or from a fork if you cannot push here.
3. Make the change, with tests and docs.
4. Run `python -m pip install -e '.[test]'` once, then `python -m pytest`.
5. Open a pull request, fill in the template and link the issue with `Closes #123`.

A code owner reviews every pull request. CI must pass before it can be merged.

## Commits

```
feat(connections): validate the threads setting

A negative value reached Plasma and failed with an unclear error.
Reject it when the profile loads.

Signed-off-by: Ada Lovelace <ada@example.com>
```

- **Subject:** `type(scope): summary`. Use the imperative, at most 72 characters. The scope is
  optional. Types: `feat`, `fix`, `perf`, `refactor`, `test`, `docs`, `build`, `ci`, `chore`,
  `revert`.
- **Body:** explain why, when the reason is not obvious. Wrap lines at 72 characters.
- **Sign-off:** use `git commit -s`. It certifies that you have the right to submit the change
  ([DCO](https://developercertificate.org/)). The name and email must match the commit author.
- **No AI attribution:** no AI co-author trailers and no "generated with" lines, in commits or
  pull requests. CI rejects commits that have them.
- **One change per commit.** Pull requests are merged by rebase, so every commit lands on `main`
  as written and must pass the tests.

To check your commits locally, install [`just`](https://github.com/casey/just) and
[`committed`](https://github.com/crate-ci/committed), then run `just commits`.

## Update your branch

Rebase, do not merge `main` into your branch:

```sh
git fetch origin main
git rebase origin/main
git push --force-with-lease
```

This needs a full clone. If yours is shallow or has only one branch, run this first (leave out
`--unshallow` if the clone is not shallow):

```sh
git remote set-branches origin '*'
git fetch --unshallow origin
```

Pushing cancels existing approvals, so do this when a reviewer asks or just before merging.

## Report a problem

- Bugs: open an issue with the smallest example that shows the problem.
- Security problems: [report them privately](https://github.com/frivol-io/dbt-plasma/security/advisories/new).

Plasma's [CONTRIBUTING.md](https://github.com/frivol-io/plasma/blob/main/CONTRIBUTING.md) applies
here too. Everyone follows the [Code of Conduct](CODE_OF_CONDUCT.md).
