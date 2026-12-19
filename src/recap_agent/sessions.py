from datetime import date, datetime, timedelta

from pydantic import BaseModel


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
