"""The game routes. The rules are in app/game, and the runs are in store.py."""

from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request

from app.game import ChoiceRejected, Run
from app.stories import Story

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


@router.post("/runs", status_code=201, responses=NO_STORY)
def start_run(body: StartRequest, stories: Stories, runs: Runs) -> RunView:
    story = stories.get(body.story_id)
    if story is None:
        raise HTTPException(404, "story not found")
    run = Run(uuid4(), "offline", story.id, (story.turns[""],))
    runs.add(run)
    return run_view(run, story)


@router.get("/runs/{run_id}", responses=NO_RUN)
def read_run(run_id: UUID, stories: Stories, runs: Runs) -> RunView:
    try:
        run = runs.get(run_id)
    except RunNotFound:
        raise HTTPException(404, "run not found") from None
    return run_view(run, stories[run.story_id])


@router.post("/runs/{run_id}/choices", responses=NO_RUN | NOT_NOW)
def make_choice(
    run_id: UUID, body: ChoiceRequest, stories: Stories, runs: Runs
) -> RunView:
    def change(run: Run) -> Run:
        run = run.choose(body.turn, body.option)
        if run.finished:
            return run
        return run.with_turn(stories[run.story_id].turns[run.path])

    try:
        run = runs.update(run_id, change)
    except RunNotFound:
        raise HTTPException(404, "run not found") from None
    except ChoiceRejected as rejected:
        raise HTTPException(409, str(rejected)) from None
    return run_view(run, stories[run.story_id])
