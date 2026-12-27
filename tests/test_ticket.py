import json
import subprocess
from datetime import datetime, timezone

import pytest
import ticket


def shell(*command, cwd=None):
    subprocess.run(command, cwd=cwd, check=True, capture_output=True)


class FakeGitHub:
    def __init__(self):
        self.issues = {}
        self.pulls = []
        self.comments = []
        self.commit_date = now()
        self.branches = []
        self.failing = None

    def add(self, number, *labels, blocked_by=0, updated_at=None):
        self.issues[number] = {
            "number": number,
            "title": f"Ticket {number}",
            "state": "open",
            "labels": [{"name": name} for name in labels],
            "issue_dependencies_summary": {"blocked_by": blocked_by},
            "updated_at": updated_at or now(),
            "assignees": [],
        }

    def labels(self, number):
        return ticket.labels(self.issues[number])

    def api(self, path, method="GET", body=None):
        path = path.removeprefix(f"{ticket.REPO}/")
        if self.failing and self.failing in f"{method} {path}":
            raise ticket.TicketError("HTTP 502")
        if path == "user":
            return {"login": "ada"}
        if path.startswith("issues?"):
            return list(self.issues.values())
        if path.startswith("pulls?"):
            return self.pulls
        if path.startswith("git/matching-refs/"):
            return [{"ref": f"refs/heads/{b}", "object": {"sha": "abc"}} for b in self.branches]
        if path.startswith("commits/"):
            return {"commit": {"committer": {"date": self.commit_date}}}
        _, number, *rest = path.split("/")
        issue = self.issues[int(number)]
        if not rest:
            return dict(issue)
        if rest[0] == "labels" and method == "POST":
            issue["labels"] = issue["labels"] + [{"name": name} for name in body["labels"]]
        elif rest[0] == "labels" and method == "DELETE":
            issue["labels"] = [x for x in issue["labels"] if x["name"] != rest[1]]
        elif rest[0] == "assignees" and method == "POST":
            issue["assignees"] = issue["assignees"] + [{"login": x} for x in body["assignees"]]
        elif rest[0] == "assignees" and method == "DELETE":
            issue["assignees"] = [
                x for x in issue["assignees"] if x["login"] not in body["assignees"]
            ]
        elif rest[0] == "comments":
            self.comments.append(body["body"])
        else:
            raise AssertionError(f"unexpected call: {method} {path}")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture
def github(monkeypatch):
    fake = FakeGitHub()
    monkeypatch.setattr(ticket, "api", fake.api)
    return fake


@pytest.fixture
def clones(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Ada")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "ada@example.com")
    remote = tmp_path / ticket.NAME
    first, second = tmp_path / "first", tmp_path / "second"
    shell("git", "init", "--bare", "--initial-branch=main", str(remote))
    shell("git", "clone", str(remote), str(first))
    shell("git", "switch", "-c", "main", cwd=first)
    shell("git", "commit", "--allow-empty", "-m", "start", cwd=first)
    shell("git", "push", "origin", "main", cwd=first)
    shell("git", "clone", str(remote), str(second))
    monkeypatch.chdir(first)
    return first, second


def test_claim_creates_branch_and_updates_ticket(github, clones):
    github.add(2, ticket.READY)

    assert ticket.main(["claim", "2"]) == 0

    assert github.labels(2) == {ticket.WORKING}
    assert github.issues[2]["assignees"] == [{"login": "ada"}]
    assert ticket.git("branch", "--show-current") == "claude/issue-2"
    assert ticket.git("ls-remote", "origin", "refs/heads/claude/issue-2")


@pytest.mark.parametrize("main_moved", [False, True])
def test_only_one_agent_can_claim(github, clones, monkeypatch, capsys, main_moved):
    first, second = clones
    github.add(2, ticket.READY)
    assert ticket.main(["claim", "2"]) == 0
    if main_moved:
        shell("git", "commit", "--allow-empty", "-m", "next", cwd=second)
        shell("git", "push", "origin", "main", cwd=second)

    github.add(2, ticket.READY)
    monkeypatch.chdir(second)

    assert ticket.main(["claim", "2"]) == 1
    assert "already claimed" in capsys.readouterr().err
    assert github.labels(2) == {ticket.READY}


@pytest.mark.parametrize(
    ("labels", "blocked_by", "message"),
    [((), 0, "does not have"), ((ticket.READY,), 1, "blocked by 1")],
)
def test_claim_refuses_tickets_that_are_not_ready(
    github, clones, capsys, labels, blocked_by, message
):
    github.add(2, *labels, blocked_by=blocked_by)

    assert ticket.main(["claim", "2"]) == 1

    assert message in capsys.readouterr().err
    assert not ticket.git("ls-remote", "origin", "refs/heads/claude/issue-2")


def test_claim_refuses_a_closed_issue(github, clones, capsys):
    github.add(2, ticket.READY)
    github.issues[2]["state"] = "closed"

    assert ticket.main(["claim", "2"]) == 1
    assert "not an open issue" in capsys.readouterr().err


def test_claim_refuses_a_fork(github, clones, capsys):
    github.add(2, ticket.READY)
    shell("git", "remote", "set-url", "origin", "https://github.com/ada/dbt-plasma")

    assert ticket.main(["claim", "2"]) == 1
    assert "not a fork" in capsys.readouterr().err


def test_pushed_tags_do_not_count_as_a_claim(github, clones, monkeypatch):
    github.add(2, ticket.READY)
    ticket.main(["claim", "2"])
    monkeypatch.chdir(clones[1])
    shell("git", "config", "push.followTags", "true")
    shell("git", "tag", "-a", "v9", "-m", "v9")

    assert not ticket.create_remote_branch("claude/issue-2")


def test_claim_reports_a_half_finished_setup(github, clones, capsys):
    github.add(2, ticket.READY)
    github.failing = "POST issues/2/labels"

    assert ticket.main(["claim", "2"]) == 1
    assert "You hold claude/issue-2" in capsys.readouterr().err


@pytest.mark.parametrize("option", ["--depth=1", "--single-branch"])
def test_plain_git_push_works_after_claim(github, clones, monkeypatch, tmp_path, option):
    github.add(2, ticket.READY)
    clone = tmp_path / "small"
    shell("git", "clone", option, f"file://{tmp_path / ticket.NAME}", str(clone))
    monkeypatch.chdir(clone)

    assert ticket.main(["claim", "2"]) == 0
    shell("git", "commit", "--allow-empty", "-m", "work")
    shell("git", "push")

    assert ticket.git("rev-parse", "HEAD") in ticket.git("ls-remote", "origin")


def test_resume_explains_a_diverged_branch(github, clones, capsys):
    github.add(2, ticket.READY)
    ticket.main(["claim", "2"])
    shell("git", "commit", "--allow-empty", "-m", "local")
    second = clones[1]
    shell("git", "fetch", "origin", cwd=second)
    shell("git", "switch", "claude/issue-2", cwd=second)
    shell("git", "commit", "--allow-empty", "-m", "remote", cwd=second)
    shell("git", "push", cwd=second)
    ticket.main(["block", "2", "Why?"])

    assert ticket.main(["resume", "2"]) == 1
    assert "git branch -m claude/issue-2" in capsys.readouterr().err


def test_api_list_reads_every_page(monkeypatch):
    pages = {1: [{}] * 100, 2: [{}] * 3}

    def fake_run(*command, stdin=None):
        return json.dumps(pages[int(command[2].rpartition("page=")[2])])

    monkeypatch.setattr(ticket, "run", fake_run)

    assert len(ticket.api_list("issues?state=open")) == 103


def test_claim_respects_the_limit(github, clones, capsys):
    github.add(2, ticket.READY)
    github.add(3, ticket.WORKING)
    github.add(4, ticket.WORKING)

    assert ticket.main(["claim", "2"]) == 1
    assert "#3, #4" in capsys.readouterr().err


def test_claim_refuses_a_dirty_tree(github, clones, capsys):
    github.add(2, ticket.READY)
    (clones[0] / "notes.txt").write_text("draft")

    assert ticket.main(["claim", "2"]) == 1
    assert "Commit or stash" in capsys.readouterr().err


def test_push_failure_is_not_reported_as_claimed(github, clones, capsys):
    github.add(2, ticket.READY)
    hook = clones[0].parent / ticket.NAME / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)

    assert ticket.main(["claim", "2"]) == 1
    assert "Could not create" in capsys.readouterr().err


def test_block_then_resume(github, clones, monkeypatch):
    github.add(2, ticket.READY)
    ticket.main(["claim", "2"])

    assert ticket.main(["block", "2", "Which path?"]) == 0
    assert github.comments == ["Blocked: Which path?"]
    assert github.labels(2) == {ticket.BLOCKED}

    monkeypatch.chdir(clones[1])
    assert ticket.main(["resume", "2"]) == 0
    assert github.labels(2) == {ticket.WORKING}
    assert ticket.git("branch", "--show-current") == "claude/issue-2"


def test_release_frees_an_unused_claim(github, clones):
    github.add(2, ticket.READY)
    ticket.main(["claim", "2"])

    assert ticket.main(["release", "2"]) == 0

    assert github.labels(2) == {ticket.READY}
    assert github.issues[2]["assignees"] == []
    assert not ticket.git("ls-remote", "origin", "refs/heads/claude/issue-2")


def test_release_can_be_repeated_after_a_failure(github, clones):
    github.add(2, ticket.READY)
    ticket.main(["claim", "2"])
    github.failing = "POST issues/2/labels"
    assert ticket.main(["release", "2"]) == 1

    github.failing = None
    assert ticket.main(["release", "2"]) == 0
    assert github.labels(2) == {ticket.READY}


@pytest.mark.parametrize(("labels", "state"), [((), "open"), ((ticket.WORKING,), "closed")])
def test_release_refuses_tickets_no_agent_holds(github, clones, capsys, labels, state):
    github.add(2, *labels)
    github.issues[2]["state"] = state

    assert ticket.main(["release", "2"]) == 1

    assert "not an open issue that an agent holds" in capsys.readouterr().err
    assert ticket.READY not in github.labels(2)


def test_release_explains_shallow_clones(github, clones, monkeypatch, capsys, tmp_path):
    github.add(2, ticket.READY)
    ticket.main(["claim", "2"])
    shell("git", "commit", "--allow-empty", "-m", "next", cwd=clones[1])
    shell("git", "push", "origin", "main", cwd=clones[1])
    shallow = tmp_path / "shallow"
    shell("git", "clone", "--depth=1", f"file://{tmp_path / ticket.NAME}", str(shallow))
    monkeypatch.chdir(shallow)

    assert ticket.main(["release", "2"]) == 1
    assert "--unshallow" in capsys.readouterr().err

    shell("git", "fetch", "--unshallow", "origin", "main")
    assert ticket.main(["release", "2"]) == 0


def test_release_keeps_a_branch_with_work(github, clones, capsys):
    github.add(2, ticket.READY)
    ticket.main(["claim", "2"])
    shell("git", "commit", "--allow-empty", "-m", "work")
    shell("git", "push", "origin", "claude/issue-2")

    assert ticket.main(["release", "2"]) == 1

    assert "Nothing was deleted" in capsys.readouterr().err
    assert ticket.git("ls-remote", "origin", "refs/heads/claude/issue-2")


def test_list_groups_tickets(github, capsys):
    old = "2020-01-01T00:00:00Z"
    github.commit_date = old
    github.add(2, ticket.READY, "priority:p1")
    github.add(3, ticket.READY, "priority:p0")
    github.add(4, ticket.READY, blocked_by=1)
    github.add(5, ticket.WORKING, updated_at=old)
    github.add(6, ticket.WORKING, updated_at=old)
    github.add(7, ticket.BLOCKED)
    github.add(8, ticket.WORKING, updated_at=old)
    github.branches = ["claude/issue-5", "claude/issue-6"]
    github.pulls = [{"number": 9, "head": {"ref": "claude/issue-6"}, "updated_at": old}]

    assert ticket.main(["list"]) == 0

    output = capsys.readouterr().out
    assert "Ready to claim\n  #3 Ticket 3\n  #2 Ticket 2\n" in output
    assert "Waiting for other issues\n  #4 Ticket 4\n" in output
    assert "#5 Ticket 5 (stale" in output
    assert "#6 Ticket 6 (PR #9)\n" in output
    assert "#8 Ticket 8 (branch missing" in output
    assert "Needs a person\n  #7 Ticket 7\n" in output
