#!/usr/bin/env python3
"""Claim and track agent tickets. The rules are in COORDINATION.md."""

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone

REPO = "repos/frivol-io/dbt-plasma"
READY, WORKING, BLOCKED = "agent:ready", "agent:working", "agent:blocked"
MAX_ACTIVE = 2
STALE_AFTER = timedelta(hours=24)


class TicketError(Exception):
    pass


def run(*command: str, stdin: str | None = None) -> str:
    try:
        result = subprocess.run(command, input=stdin, capture_output=True, text=True)
    except FileNotFoundError:
        raise TicketError(f"{command[0]} is not installed.") from None
    if result.returncode != 0:
        raise TicketError(f"{' '.join(command)} failed:\n{result.stderr.strip()}")
    return result.stdout


def git(*args: str) -> str:
    return run("git", *args).strip()


def api(path: str, method: str = "GET", body: dict | None = None):
    command = ["gh", "api", path, "--method", method]
    if body is not None:
        command += ["--input", "-"]
    output = run(*command, stdin=json.dumps(body) if body is not None else None)
    return json.loads(output) if output.strip() else None


def api_list(path: str) -> list[dict]:
    items: list[dict] = []
    page = 1
    while True:
        batch = api(f"{path}&per_page=100&page={page}")
        items += batch
        if len(batch) < 100:
            return items
        page += 1


def branch_for(number: int) -> str:
    return f"claude/issue-{number}"


def labels(issue: dict) -> set[str]:
    return {label["name"] for label in issue["labels"]}


def open_blockers(issue: dict) -> int:
    return issue["issue_dependencies_summary"]["blocked_by"]


def priority(issue: dict) -> tuple[str, int]:
    found = sorted(name for name in labels(issue) if name.startswith("priority:"))
    return (found[0] if found else "priority:p9", issue["number"])


def open_issues() -> list[dict]:
    issues = api_list(f"{REPO}/issues?state=open")
    return sorted((i for i in issues if "pull_request" not in i), key=priority)


def set_state(issue: dict, state: str) -> None:
    path = f"{REPO}/issues/{issue['number']}/labels"
    api(path, "POST", {"labels": [state]})
    for old in {READY, WORKING, BLOCKED} & labels(issue) - {state}:
        api(f"{path}/{old}", "DELETE")


def require_clean_tree() -> None:
    if git("status", "--porcelain"):
        raise TicketError("Commit or stash your changes first.")


def fetch(branch: str) -> None:
    git("fetch", "origin", f"+refs/heads/{branch}:refs/remotes/origin/{branch}")


def create_remote_branch(branch: str) -> bool:
    """Return True only if this call created the branch.

    git push also exits 0 when the branch already exists at the same commit, so
    the exit code alone cannot tell who won.
    """
    ref = f"refs/heads/{branch}"
    command = ["git", "push", "--porcelain", f"--force-with-lease={ref}:", "origin"]
    command.append(f"refs/remotes/origin/main:{ref}")
    result = subprocess.run(command, capture_output=True, text=True)
    if any(line.startswith("*\t") for line in result.stdout.splitlines()):
        return True
    if git("ls-remote", "origin", ref):
        return False
    raise TicketError(f"Could not create {branch}:\n{result.stderr.strip()}")


def switch_to(branch: str) -> None:
    fetch(branch)
    if git("branch", "--list", branch):
        git("switch", branch)
        git("merge", "--ff-only", f"origin/{branch}")
    else:
        git("switch", "--create", branch, f"origin/{branch}")


def check_capacity() -> None:
    active = [i["number"] for i in open_issues() if WORKING in labels(i)]
    if len(active) >= MAX_ACTIVE:
        tickets = ", ".join(f"#{n}" for n in active)
        raise TicketError(f"The limit of {MAX_ACTIVE} active tickets is reached: {tickets}.")


def claim(number: int) -> None:
    require_clean_tree()
    issue = api(f"{REPO}/issues/{number}")
    if "pull_request" in issue or issue["state"] != "open":
        raise TicketError(f"#{number} is not an open issue.")
    if READY not in labels(issue):
        raise TicketError(f"#{number} does not have the {READY} label.")
    if open_blockers(issue):
        raise TicketError(f"#{number} is blocked by {open_blockers(issue)} open issue(s).")
    check_capacity()

    user = api("user")["login"]
    branch = branch_for(number)
    fetch("main")
    if not create_remote_branch(branch):
        raise TicketError(f"#{number} is already claimed: {branch} exists. Pick another ticket.")
    try:
        set_state(issue, WORKING)
        api(f"{REPO}/issues/{number}/assignees", "POST", {"assignees": [user]})
        switch_to(branch)
    except TicketError as error:
        raise TicketError(
            f"You hold {branch}, but setup did not finish. "
            f"Tell a maintainer, and do not start work.\n{error}"
        ) from error
    print(f"Claimed #{number} for {user}. You are on {branch}.")


def resume(number: int) -> None:
    require_clean_tree()
    issue = api(f"{REPO}/issues/{number}")
    if issue["state"] != "open" or BLOCKED not in labels(issue):
        raise TicketError(f"#{number} is not an open issue with the {BLOCKED} label.")
    check_capacity()
    switch_to(branch_for(number))
    set_state(issue, WORKING)
    print(f"Resumed #{number}. You are on {branch_for(number)}.")


def block(number: int, reason: str) -> None:
    issue = api(f"{REPO}/issues/{number}")
    if WORKING not in labels(issue):
        raise TicketError(f"#{number} does not have the {WORKING} label.")
    api(f"{REPO}/issues/{number}/comments", "POST", {"body": f"Blocked: {reason}"})
    set_state(issue, BLOCKED)
    print(f"Marked #{number} as blocked. Its branch is kept.")


def release(number: int) -> None:
    issue = api(f"{REPO}/issues/{number}")
    branch = branch_for(number)
    ref = f"refs/heads/{branch}"
    fetch("main")
    fetch(branch)
    commit = git("rev-parse", f"origin/{branch}")
    if git("rev-list", f"origin/main..{commit}"):
        raise TicketError(f"{branch} has commits that are not on main. Nothing was deleted.")
    git("push", f"--force-with-lease={ref}:{commit}", "origin", f":{ref}")
    set_state(issue, READY)
    print(f"Released #{number}. It is ready to claim again.")


def last_activity(issue: dict, pull: dict | None) -> datetime:
    times = [issue["updated_at"]]
    if pull:
        times.append(pull["updated_at"])
    commit = api(f"{REPO}/commits/{branch_for(issue['number'])}")
    times.append(commit["commit"]["committer"]["date"])
    return max(datetime.fromisoformat(t.replace("Z", "+00:00")) for t in times)


def show() -> None:
    issues = open_issues()
    pulls = {p["head"]["ref"]: p for p in api_list(f"{REPO}/pulls?state=open")}
    ready = [i for i in issues if READY in labels(i)]
    sections: dict[str, list[str]] = {
        "Ready to claim": [title(i) for i in ready if not open_blockers(i)],
        "Waiting for other issues": [title(i) for i in ready if open_blockers(i)],
        "In progress": [],
        "Needs a person": [title(i) for i in issues if BLOCKED in labels(i)],
    }
    for issue in issues:
        if WORKING not in labels(issue):
            continue
        pull = pulls.get(branch_for(issue["number"]))
        idle = datetime.now(timezone.utc) - last_activity(issue, pull)
        line = title(issue)
        if pull:
            line += f" (PR #{pull['number']})"
        elif idle > STALE_AFTER:
            line += f" (stale: no activity for {int(idle.total_seconds() // 3600)}h)"
        sections["In progress"].append(line)
    for name, lines in sections.items():
        print(name)
        print("\n".join(f"  {line}" for line in lines) or "  none")


def title(issue: dict) -> str:
    return f"#{issue['number']} {issue['title']}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="show tickets by state")
    for name, text in {
        "claim": "claim a ready ticket and switch to its branch",
        "resume": "continue a blocked ticket",
        "release": "give up a claim that has no commits",
        "block": "say why you are stuck and ask for a person",
    }.items():
        command = commands.add_parser(name, help=text)
        command.add_argument("number", type=int)
        if name == "block":
            command.add_argument("reason")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            show()
        elif args.command == "block":
            block(args.number, args.reason)
        else:
            {"claim": claim, "resume": resume, "release": release}[args.command](args.number)
    except TicketError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
