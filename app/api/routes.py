"""The game routes. The rules are in app/game, and the runs are in store.py.

Every run route needs a logged-in user, and reaches only that user's runs.
"""

from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request

from app.game import ChoiceRejected, Run
from app.stories import Story

from .accounts import NOT_LOGGED_IN, CurrentUser
from .schemas import (
    ChoiceRequest,
    RunView,
    StartRequest,
    StorySummary,
    run_view,
    story_summary,
)
from .store import RunNotFound, RunStore

router = APIRouter(prefix="/api", tags=["game"])

NO_STORY = {404: {"description": "No story has this ID"}}
NO_RUN = {404: {"description": "No run has this ID"}}
NOT_NOW = {409: {"description": "Not the current turn, or the run is finished"}}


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


@router.get("/runs/{run_id}", responses=NOT_LOGGED_IN | NO_RUN)
def read_run(run_id: UUID, user: CurrentUser, stories: Stories, runs: Runs) -> RunView:
    try:
        run = runs.get(run_id, user.id)
    except RunNotFound:
        raise HTTPException(404, "run not found") from None
    return run_view(run, stories[run.story_id])


@router.post("/runs/{run_id}/choices", responses=NOT_LOGGED_IN | NO_RUN | NOT_NOW)
def make_choice(
    run_id: UUID,
    body: ChoiceRequest,
    user: CurrentUser,
    stories: Stories,
    runs: Runs,
) -> RunView:
    def change(run: Run) -> Run:
        run = run.choose(body.turn, body.option)
        if run.finished:
            return run
        return run.with_turn(stories[run.story_id].turns[run.path])

    try:
        run = runs.update(run_id, user.id, change)
    except RunNotFound:
        raise HTTPException(404, "run not found") from None
    except ChoiceRejected as rejected:
        raise HTTPException(409, str(rejected)) from None
    return run_view(run, stories[run.story_id])
