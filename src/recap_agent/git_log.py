import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from recap_agent.sessions import Commit, Session

COMMIT_GRACE = timedelta(minutes=30)
_FIELD_SEP = "\x1f"


def _git(project_dir: str, *args: str) -> str | None:
    if not project_dir or not Path(project_dir).is_dir():
        return None
    try:
        result = subprocess.run(
            ["git", "-C", project_dir, *args],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return None
    return result.stdout


def commits_between(project_dir: str, since: datetime, until: datetime) -> list[Commit]:
    author = (_git(project_dir, "config", "user.email") or "").strip()
    args = [
        "log",
        "--all",
        f"--since={since.isoformat()}",
        f"--until={until.isoformat()}",
        f"--format=%H{_FIELD_SEP}%cI{_FIELD_SEP}%s",
    ]
    if author:
        args += ["--fixed-strings", f"--author={author}"]
    output = _git(project_dir, *args)
    if not output:
        return []

    commits = []
    for line in output.splitlines():
        sha, timestamp, message = line.split(_FIELD_SEP, 2)
        commits.append(
            Commit(sha=sha[:7], timestamp=datetime.fromisoformat(timestamp), message=message)
        )
    return sorted(commits, key=lambda commit: commit.timestamp)


def attach_commits(sessions: list[Session]) -> list[Session]:
    return [
        session.model_copy(
            update={
                "commits": commits_between(
                    session.project_dir, session.started_at, session.ended_at + COMMIT_GRACE
                )
            }
        )
        for session in sessions
    ]
