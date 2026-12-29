"""What the API accepts and returns.

Responses are built field by field and never contain a Turn, so an option's effects
cannot leak. Lessons appear only in the debrief.
"""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.auth import PASSWORD_MAX, PASSWORD_MIN, USERNAME_PATTERN
from app.game import MITRE_TECHNIQUES, Meters, Run, Turn, rank, score
from app.stories import Story


class RequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterRequest(RequestBody):
    username: Annotated[str, Field(pattern=USERNAME_PATTERN)]
    password: Annotated[str, Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)]


class LoginRequest(RequestBody):
    """No rules here: a name or password no account can have is a normal 401."""

    username: str
    password: str


class StartRequest(RequestBody):
    story_id: str


class ChoiceRequest(RequestBody):
    turn: Annotated[int, Field(strict=True, ge=1, le=3)]
    option: Literal["A", "B", "C"]


class RegisteredView(BaseModel):
    username: str


class LoginView(BaseModel):
    token: str
    username: str  # as typed at registration
    expires_at: datetime


class StorySummary(BaseModel):
    id: str
    title: str
    intro: str


class StoryName(BaseModel):
    id: str | None  # None for a live run
    title: str | None  # None for a live run, or if the story was removed


class MetersView(BaseModel):
    uptime: int
    exposure: int  # raw: lower is better
    evidence: int
    speed: int


class Mitre(BaseModel):
    id: str
    name: str


class OptionView(BaseModel):
    id: str
    text: str
    hint: str


class TurnView(BaseModel):
    number: int
    title: str
    mitre: Mitre
    situation: str
    logs: list[str]
    options: list[OptionView]


class Lesson(BaseModel):
    turn: int
    title: str
    option: str
    text: str
    lesson: str


class Debrief(BaseModel):
    lessons: list[Lesson]


class Result(BaseModel):
    score: int
    rank: str
    debrief: Debrief | None  # None if the lessons of a saved run are not known


class RunView(BaseModel):
    id: UUID
    mode: Literal["live", "offline"]
    status: Literal["playing", "finished"]
    story: StoryName
    path: str
    meters: MetersView
    turn: TurnView | None  # None when finished
    result: Result | None  # None while playing


class SavedRunSummary(BaseModel):
    """One entry of My runs."""

    id: UUID
    finished_at: datetime
    story: StoryName
    mode: Literal["live", "offline"]
    score: int
    rank: str
    path: str


class LeaderboardEntry(BaseModel):
    """The best run of one player. Its place is its position in the list."""

    username: str
    score: int
    rank: str
    mode: Literal["live", "offline"]
    story: StoryName
    you: bool  # the user who asks


def story_summary(story: Story) -> StorySummary:
    return StorySummary(id=story.id, title=story.title, intro=story.intro)


def run_view(run: Run, story: Story) -> RunView:
    return RunView(
        id=run.id,
        mode=run.mode,
        status="finished" if run.finished else "playing",
        story=StoryName(id=story.id, title=story.title),
        path=run.path,
        meters=meters_view(run.meters),
        turn=None if run.finished else turn_view(run.turns[-1]),
        result=result_view(run) if run.finished else None,
    )


def meters_view(meters: Meters) -> MetersView:
    return MetersView(
        uptime=meters.uptime,
        exposure=meters.exposure,
        evidence=meters.evidence,
        speed=meters.speed,
    )


def turn_view(turn: Turn) -> TurnView:
    return TurnView(
        number=turn.turn,
        title=turn.title,
        mitre=Mitre(id=turn.mitre, name=MITRE_TECHNIQUES[turn.mitre]),
        situation=turn.situation,
        logs=list(turn.logs),
        options=[
            OptionView(id=option.id, text=option.text, hint=option.hint)
            for option in turn.options
        ],
    )


def result_view(run: Run) -> Result:
    points = score(run.meters)
    return Result(score=points, rank=rank(points), debrief=debrief_view(run))


def debrief_view(run: Run) -> Debrief:
    lessons = [
        Lesson(
            turn=turn.turn,
            title=turn.title,
            option=option.id,
            text=option.text,
            lesson=option.lesson,
        )
        for turn, chosen in zip(run.turns, run.path, strict=True)
        for option in turn.options
        if option.id == chosen
    ]
    return Debrief(lessons=lessons)
