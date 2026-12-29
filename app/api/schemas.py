"""What the API accepts and returns.

Responses are built field by field and never contain a Turn, so an option's effects
cannot leak. Lessons appear only in the debrief.
"""

from collections.abc import Sequence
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


class MedalChoice(RequestBody):
    medal: str | None  # None must be sent, not left out


class PictureChoice(RequestBody):
    picture: str | None  # None must be sent, not left out


class RegisteredView(BaseModel):
    username: str


class PictureView(BaseModel):
    id: str
    name: str
    url: str


class LoginView(BaseModel):
    token: str
    username: str  # as typed at registration
    picture: PictureView | None  # None: the first letter of the username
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


class MedalName(BaseModel):
    id: str
    name: str
    url: str


class Result(BaseModel):
    score: int
    rank: str
    medals: list[MedalName]  # those that this run was the first to earn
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
    picture: PictureView | None  # an upload as its address only
    medal: MedalName | None  # the displayed one


class Progress(BaseModel):
    done: int
    goal: int


class MedalView(MedalName):
    rule: str
    earned: bool
    progress: Progress | None  # only for a goal above 1 that is not reached


class ProfileView(BaseModel):
    username: str
    runs: int  # finished ones
    best_score: int | None  # None without runs
    medal: MedalName | None  # the displayed one
    picture: PictureView | None  # None: the first letter of the username
    medals: list[MedalView]
    pictures: list[PictureView]  # those that this user can choose


def story_summary(story: Story) -> StorySummary:
    return StorySummary(id=story.id, title=story.title, intro=story.intro)


def run_view(run: Run, story: Story, medals: Sequence[MedalName] = ()) -> RunView:
    """`medals` are those that a finished run was the first to earn."""
    return RunView(
        id=run.id,
        mode=run.mode,
        status="finished" if run.finished else "playing",
        story=StoryName(id=story.id, title=story.title),
        path=run.path,
        meters=meters_view(run.meters),
        turn=None if run.finished else turn_view(run.turns[-1]),
        result=result_view(run, medals) if run.finished else None,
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


def result_view(run: Run, medals: Sequence[MedalName]) -> Result:
    points = score(run.meters)
    return Result(
        score=points,
        rank=rank(points),
        medals=list(medals),
        debrief=debrief_view(run),
    )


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
