import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from recap_agent.git_log import attach_commits, commits_between
from recap_agent.sessions import Session, UserMessage


def _commit(repo: Path, message: str, when: str, email: str = "1+me@example.com") -> None:
    env = {
        **os.environ,
        "GIT_AUTHOR_DATE": when,
        "GIT_COMMITTER_DATE": when,
        "GIT_AUTHOR_EMAIL": email,
        "GIT_COMMITTER_EMAIL": email,
    }
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-q", "--allow-empty", "-m", message],
        check=True,
        env=env,
    )


def _repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.email", "1+me@example.com"])
    subprocess.run(["git", "-C", str(tmp_path), "config", "user.name", "Me"])
    _commit(tmp_path, "old work", "2026-12-07T10:00:00+00:00")
    _commit(tmp_path, "fix login", "2026-12-08T12:20:00+00:00")
    _commit(tmp_path, "teammate work", "2026-12-08T12:25:00+00:00", "other@example.com")
    _commit(tmp_path, "add tests", "2026-12-08T12:50:00+00:00")
    return tmp_path


def test_commits_between_filters_by_window_and_author(tmp_path: Path) -> None:
    repo = _repo(tmp_path)

    commits = commits_between(
        str(repo),
        datetime(2026, 12, 8, 12, 0, tzinfo=UTC),
        datetime(2026, 12, 8, 13, 0, tzinfo=UTC),
    )

    assert [commit.message for commit in commits] == ["fix login", "add tests"]


def test_commits_between_handles_missing_repo(tmp_path: Path) -> None:
    since = datetime(2026, 12, 8, tzinfo=UTC)

    assert commits_between(str(tmp_path / "missing"), since, since) == []


def test_attach_commits_uses_session_window_with_grace(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    session = Session(
        session_id="s1",
        title="ABC-123",
        project_dir=str(repo),
        started_at=datetime(2026, 12, 8, 12, 0, tzinfo=UTC),
        ended_at=datetime(2026, 12, 8, 12, 30, tzinfo=UTC),
        user_messages=[UserMessage(timestamp=datetime(2026, 12, 8, 12, 0, tzinfo=UTC), text="x")],
    )

    [result] = attach_commits([session])

    assert [commit.message for commit in result.commits] == ["fix login", "add tests"]
