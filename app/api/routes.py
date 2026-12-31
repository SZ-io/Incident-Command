"""The game routes. The rules are in app/game, the runs being played are in store.py,
and the finished ones are in the database (saved.py).

Every run route needs a logged-in user, and reaches only that user's runs. The one
exception is the leaderboard, which shows the best run of each player.
"""

from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request

from app import db
from app.game import ChoiceRejected, Run, standings, unlocks
from app.stories import Story

from .accounts import NOT_LOGGED_IN, CurrentUser, DbSession
from .medals import finished_runs
from .saved import (
    leaderboard_entry,
    outcome,
    save_finished,
    saved_summary,
    saved_view,
)
from .schemas import (
    ChoiceRequest,
    LeaderboardEntry,
    RunView,
    SavedRunSummary,
    StartRequest,
    StoryMap,
    StorySummary,
    run_view,
    story_summary,
)
from .store import RunNotFound, RunStore
from .story_map import story_map

router = APIRouter(prefix="/api", tags=["game"])

NO_STORY = {404: {"description": "No story has this ID"}}
NO_RUN = {404: {"description": "No run has this ID"}}
NOT_NOW = {409: {"description": "Not the current turn, or the run is finished"}}
NOT_SAVED = {503: {"description": "The run could not be saved. It is unchanged"}}


def get_stories(request: Request) -> dict[str, Story]:
    return request.app.state.stories


def get_runs(request: Request) -> RunStore:
    return request.app.state.runs


Stories = Annotated[dict[str, Story], Depends(get_stories)]
Runs = Annotated[RunStore, Depends(get_runs)]


@router.get("/stories")
def list_stories(stories: Stories) -> list[StorySummary]:
    return [story_summary(story) for story in stories.values()]


@router.post("/runs", status_code=201, responses=NOT_LOGGED_IN | NO_STORY)
def start_run(
    body: StartRequest, user: CurrentUser, stories: Stories, runs: Runs
) -> RunView:
    story = stories.get(body.story_id)
    if story is None:
        raise HTTPException(404, "story not found")
    run = Run(uuid4(), user.id, "offline", story.id, (story.turns[""],))
    runs.add(run)
    return run_view(run, story)


@router.get("/runs", responses=NOT_LOGGED_IN)
def list_runs(
    user: CurrentUser, stories: Stories, session: DbSession
) -> list[SavedRunSummary]:
    """The user's finished runs, newest first."""
    return [
        saved_summary(record, stories.get(record.story_id))
        for record in db.list_runs(session, user.id)
    ]


@router.get("/story-map", responses=NOT_LOGGED_IN)
def read_story_map(user: CurrentUser, stories: Stories, session: DbSession) -> StoryMap:
    """What the user has reached in each offline story, and nothing about the rest."""
    return story_map(finished_runs(db.list_runs(session, user.id)), stories)


@router.get("/leaderboard", responses=NOT_LOGGED_IN)
def leaderboard(
    user: CurrentUser, stories: Stories, session: DbSession
) -> list[LeaderboardEntry]:
    """The best run of each player, best first, at most 20 players."""
    own = finished_runs(db.list_runs(session, user.id))
    earned, unlocked = standings(own), unlocks(own)
    return [
        leaderboard_entry(row, stories.get(row.story_id), user.id, earned, unlocked)
        for row in db.leaderboard(session)
    ]


@router.get("/runs/{run_id}", responses=NOT_LOGGED_IN | NO_RUN)
def read_run(
    run_id: UUID, user: CurrentUser, stories: Stories, runs: Runs, session: DbSession
) -> RunView:
    try:
        run = runs.get(run_id, user.id)
    except RunNotFound:
        run = None
    if run and run.finished:
        return run_view(run, stories[run.story_id], outcome(session, user.id, run_id))
    # The record comes before a run at Turn 3: the save can work and still look failed.
    if record := db.find_run(session, run_id, user.id):
        story = stories.get(record.story_id)
        return saved_view(record, story, outcome(session, user.id, run_id))
    if run is None:
        raise HTTPException(404, "run not found")
    return run_view(run, stories[run.story_id])


@router.post(
    "/runs/{run_id}/choices",
    responses=NOT_LOGGED_IN | NO_RUN | NOT_NOW | NOT_SAVED,
)
def make_choice(
    run_id: UUID,
    body: ChoiceRequest,
    user: CurrentUser,
    stories: Stories,
    runs: Runs,
    session: DbSession,
) -> RunView:
    def change(run: Run) -> Run:
        after = run.choose(body.turn, body.option)
        if not after.finished:
            return after.with_turn(stories[after.story_id].turns[after.path])
        # The path of the record that counts.
        path = save_finished(session, after, stories[after.story_id])
        return run.choose(body.turn, path[-1])

    try:
        run = runs.update(run_id, user.id, change)
    except RunNotFound:
        if db.find_run(session, run_id, user.id):
            raise HTTPException(409, "the run is finished") from None
        raise HTTPException(404, "run not found") from None
    except ChoiceRejected as rejected:
        raise HTTPException(409, str(rejected)) from None
    except db.SaveFailed:
        raise HTTPException(503, "could not save the run") from None
    if run.path[-1] != body.option:  # an earlier save had another option
        raise HTTPException(409, "the run is finished")
    brought = None
    if run.finished:  # it is saved, so it counts, and its lock is free
        brought = outcome(session, user.id, run_id, just_finished=True)
    return run_view(run, stories[run.story_id], brought)
