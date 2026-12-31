"""What the API accepts and returns.

Responses are built field by field and never contain a Turn, so an option's effects
cannot leak. Lessons appear only in the debrief.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.auth import PASSWORD_MAX, PASSWORD_MIN, USERNAME_PATTERN
from app.game import MITRE_TECHNIQUES, Kind, Meters, Run, Turn, rank, rank_note, score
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
    mode: Literal["live", "offline"] = "offline"
    story_id: str | None = None

    @model_validator(mode="after")
    def only_an_offline_run_has_a_story(self) -> Self:
        if (self.mode == "offline") != (self.story_id is not None):
            raise ValueError("an offline run needs a story_id, and a live run has none")
        return self


class RetryRequest(RequestBody):
    turn: Annotated[int, Field(strict=True, ge=1, le=3)]


class ChoiceRequest(RequestBody):
    turn: Annotated[int, Field(strict=True, ge=1, le=3)]
    option: Literal["A", "B", "C"]


class MedalChoice(RequestBody):
    medal: str | None  # None must be sent, not left out


class PictureChoice(RequestBody):
    picture: str | None  # None must be sent, not left out


class PurchaseRequest(RequestBody):
    item: str  # no price: it comes from the server


class FrameChoice(RequestBody):
    frame: str | None  # None must be sent, not left out


class RegisteredView(BaseModel):
    username: str


class PictureView(BaseModel):
    id: str
    name: str
    url: str


class FrameView(BaseModel):
    id: str  # also the name of its style
    name: str  # "???": a secret that the user who asks has not unlocked


class LoginView(BaseModel):
    token: str
    username: str  # as typed at registration
    picture: PictureView | None  # None: the first letter of the username
    frame: FrameView | None
    expires_at: datetime


class StorySummary(BaseModel):
    id: str
    title: str
    intro: str


class StoryName(BaseModel):
    id: str | None  # None for a live run
    title: str | None  # None for a live run, or if the story was removed


NO_STORY = StoryName(id=None, title=None)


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


class UnlockedSecret(BaseModel):
    kind: Kind
    id: str
    name: str
    url: str | None  # None for a frame, which is a style


class RareUnlock(BaseModel):
    """What an animation in the debrief shows."""

    effect: str  # says how it moves, not what it is for
    kind: Literal["medal", "picture", "frame"]
    name: str
    rule: str
    url: str | None  # None for a frame, which is a style


@dataclass(frozen=True)
class Outcome:
    """What a finished run brought its user."""

    points: int
    medals: list[MedalName]  # those that this run was the first to earn
    secrets: list[UnlockedSecret]  # those that this run unlocked
    unlocks: list[RareUnlock] = field(default_factory=list)  # the rare ones


class Result(BaseModel):
    score: int
    rank: str
    rank_note: str | None  # why the rank was lowered, or None if it was not
    points: int  # what this run added to the balance
    medals: list[MedalName]  # those that this run was the first to earn
    secrets: list[UnlockedSecret]  # those that this run unlocked
    unlocks: list[RareUnlock]  # only in the answer to the last choice, else empty
    debrief: Debrief | None  # None if the lessons of a saved run are not known


class LiveView(BaseModel):
    available: bool


class FailureView(BaseModel):
    """The next turn could not be written. The reason is only in the server's log."""

    can_retry: bool
    retries_left: int


class RunView(BaseModel):
    id: UUID
    mode: Literal["live", "offline"]
    # Only a live run can be "writing" or "failed": its next turn is not there.
    status: Literal["playing", "writing", "failed", "finished"]
    story: StoryName
    path: str
    meters: MetersView
    turn: TurnView | None  # only while playing
    result: Result | None  # only when finished
    failure: FailureView | None = None  # only when failed


class SavedRunSummary(BaseModel):
    """One entry of My runs."""

    id: UUID
    finished_at: datetime
    story: StoryName
    mode: Literal["live", "offline"]
    score: int
    rank: str
    path: str


class Situation(BaseModel):
    """A situation that the user has reached."""

    path: str  # one or two letters
    option: str  # the text of the option that leads here
    title: str


class Ending(BaseModel):
    """An ending that the user has found."""

    path: str  # three letters
    option: str  # the text of the last option
    score: int
    rank: str


class StoryProgress(BaseModel):
    id: str
    title: str
    situations: list[Situation]
    endings: list[Ending]


class StoryMap(BaseModel):
    """Only what the user has reached, and nothing that says what is missing."""

    stories: list[StoryProgress]


class LeaderboardEntry(BaseModel):
    """The best run of one player. Its place is its position in the list."""

    username: str
    score: int
    rank: str
    mode: Literal["live", "offline"]
    story: StoryName
    you: bool  # the user who asks
    picture: PictureView | None  # an upload as its address only
    frame: FrameView | None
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
    frame: FrameView | None
    medals: list[MedalView]
    pictures: list[PictureView]  # those that this user can choose


class StoreItem(BaseModel):
    id: str
    kind: Kind
    name: str
    price: int
    missing: int  # points; 0 if it is owned or can be bought
    url: str | None  # None for a frame, which is a style
    owned: bool
    used: bool


class SecretView(BaseModel):
    """While it is locked, only the kind is known: the name is "???", the rest is None."""

    kind: Kind
    name: str
    id: str | None
    rule: str | None
    url: str | None  # also None for a frame, which is a style
    used: bool


class StoreView(BaseModel):
    balance: int
    picture: PictureView | None  # None: the first letter of the username
    frame: FrameView | None
    items: list[StoreItem]
    secrets: list[SecretView]


def story_summary(story: Story) -> StorySummary:
    return StorySummary(id=story.id, title=story.title, intro=story.intro)


def run_view(
    run: Run,
    story: Story | None,
    outcome: Outcome | None = None,
    failure: tuple[bool, int] | None = None,
) -> RunView:
    """`story` is None for a live run. A finished run needs its outcome. `failure` is for
    a run that waits for a turn: can it be tried again, and how often.
    """
    if run.finished:
        status = "finished"
    elif run.waiting:
        status = "failed" if failure else "writing"
    else:
        status = "playing"
    name = StoryName(id=story.id, title=story.title) if story else NO_STORY
    return RunView(
        id=run.id,
        mode=run.mode,
        status=status,
        story=name,
        path=run.path,
        meters=meters_view(run.meters),
        turn=turn_view(run.turns[-1]) if status == "playing" else None,
        result=result_view(run, story, outcome) if run.finished else None,
        failure=(
            FailureView(can_retry=failure[0], retries_left=failure[1])
            if status == "failed"
            else None
        ),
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


def result_view(run: Run, story: Story | None, outcome: Outcome) -> Result:
    points = score(run.meters)
    final = rank(points, money_cap(run, story))
    return Result(
        score=points,
        rank=final,
        rank_note=rank_note(points, final),
        points=outcome.points,
        medals=outcome.medals,
        secrets=outcome.secrets,
        unlocks=outcome.unlocks,
        debrief=debrief_view(run),
    )


def money_cap(run: Run, story: Story | None) -> str | None:
    """Only a stored story knows which of its paths lose money."""
    return story.money.get(run.path) if story else None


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
