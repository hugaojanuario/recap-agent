import json
import re
from collections.abc import Iterator
from datetime import date, datetime, time, timedelta, tzinfo
from pathlib import Path
from typing import Any

from pydantic import BaseModel

DEFAULT_PROJECTS_DIR = Path.home() / ".claude" / "projects"
FILE_EDIT_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
COMMAND_TAG_PREFIXES = ("<bash-", "<command-", "<local-command-", "<system-reminder", "<task-")
MAX_MESSAGE_CHARS = 1500

_PASTED_CONTENT = re.compile(r"<pasted_content\b[^>]*>.*?</pasted_content[^>]*>", re.DOTALL)
_CODE_BLOCK = re.compile(r"```.*?```", re.DOTALL)


class UserMessage(BaseModel):
    timestamp: datetime
    text: str


class Commit(BaseModel):
    sha: str
    timestamp: datetime
    message: str


class Session(BaseModel):
    session_id: str
    title: str
    project_dir: str
    git_branch: str | None = None
    started_at: datetime
    ended_at: datetime
    user_messages: list[UserMessage]
    files_changed: list[str] = []
    commits: list[Commit] = []


def last_business_day(today: date) -> date:
    days_back = {0: 3, 6: 2}.get(today.weekday(), 1)
    return today - timedelta(days=days_back)


def iter_session_files(projects_dir: Path) -> Iterator[Path]:
    yield from sorted(projects_dir.glob("*/*.jsonl"))


def load_sessions(
    day: date, projects_dir: Path = DEFAULT_PROJECTS_DIR, tz: tzinfo | None = None
) -> list[Session]:
    day_start = datetime.combine(day, time.min, tzinfo=tz).astimezone()
    sessions = []
    for path in iter_session_files(projects_dir):
        if datetime.fromtimestamp(path.stat().st_mtime).astimezone() < day_start:
            continue
        session = parse_session(path, day, tz)
        if session is not None:
            sessions.append(session)
    return sorted(sessions, key=lambda session: session.started_at)


def clean_user_text(text: str) -> str:
    text = _PASTED_CONTENT.sub("[pasted content omitted]", text)
    text = _CODE_BLOCK.sub("[code omitted]", text)
    text = text.strip()
    if len(text) > MAX_MESSAGE_CHARS:
        text = text[:MAX_MESSAGE_CHARS] + " [...]"
    return text


def parse_session(path: Path, day: date, tz: tzinfo | None = None) -> Session | None:
    titles: dict[str, str] = {}
    project_dir = ""
    git_branch: str | None = None
    messages: list[UserMessage] = []
    files: dict[str, None] = {}
    activity: list[datetime] = []

    for entry in _read_entries(path):
        kind = entry.get("type")
        if kind == "custom-title":
            titles["custom"] = entry.get("customTitle") or titles.get("custom", "")
        elif kind == "ai-title":
            titles["ai"] = entry.get("aiTitle") or titles.get("ai", "")
        elif kind == "summary":
            titles["summary"] = entry.get("summary") or titles.get("summary", "")

        timestamp = _local_timestamp(entry, tz)
        if timestamp is None or timestamp.date() != day or entry.get("isSidechain"):
            continue

        project_dir = project_dir or entry.get("cwd", "")
        git_branch = git_branch or entry.get("gitBranch") or None

        if kind == "user":
            text = _human_text(entry)
            if text is not None:
                messages.append(UserMessage(timestamp=timestamp, text=clean_user_text(text)))
                activity.append(timestamp)
        elif kind == "assistant":
            activity.append(timestamp)
            for file_path in _edited_files(entry):
                files[_relative(file_path, project_dir)] = None
        elif kind == "file-history-delta" and entry.get("trackingPath"):
            files[_relative(entry["trackingPath"], project_dir)] = None

    if not messages:
        return None

    title = titles.get("custom") or titles.get("ai") or titles.get("summary") or ""
    return Session(
        session_id=path.stem,
        title=title or messages[0].text[:80],
        project_dir=project_dir,
        git_branch=git_branch,
        started_at=min(activity),
        ended_at=max(activity),
        user_messages=messages,
        files_changed=list(files),
    )


def _read_entries(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as file:
        for line in file:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict):
                yield entry


def _local_timestamp(entry: dict[str, Any], tz: tzinfo | None) -> datetime | None:
    raw = entry.get("timestamp")
    if not isinstance(raw, str):
        return None
    try:
        return datetime.fromisoformat(raw).astimezone(tz)
    except ValueError:
        return None


def _human_text(entry: dict[str, Any]) -> str | None:
    if entry.get("isMeta") or str(entry.get("entrypoint", "")).startswith("sdk"):
        return None
    origin = entry.get("origin")
    if isinstance(origin, dict) and origin.get("kind") != "human":
        return None

    content = entry.get("message", {}).get("content")
    if isinstance(content, list):
        if any(block.get("type") == "tool_result" for block in content):
            return None
        content = "\n".join(
            block.get("text", "") for block in content if block.get("type") == "text"
        )
    if not isinstance(content, str) or not content.strip():
        return None
    if origin is None and content.lstrip().startswith(COMMAND_TAG_PREFIXES):
        return None
    return content


def _edited_files(entry: dict[str, Any]) -> Iterator[str]:
    content = entry.get("message", {}).get("content")
    if not isinstance(content, list):
        return
    for block in content:
        if block.get("type") == "tool_use" and block.get("name") in FILE_EDIT_TOOLS:
            tool_input = block.get("input", {})
            file_path = tool_input.get("file_path") or tool_input.get("notebook_path")
            if file_path:
                yield file_path


def _relative(file_path: str, project_dir: str) -> str:
    if project_dir and file_path.startswith(project_dir.rstrip("/") + "/"):
        return file_path[len(project_dir.rstrip("/")) + 1 :]
    return file_path
