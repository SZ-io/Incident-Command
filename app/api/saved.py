"""Finished runs and their records in the database (runs spec)."""

from collections.abc import Collection
from datetime import UTC, datetime
from uuid import UUID

from app.db import Run as SavedRun
from app.db import Session, list_runs, save_run
from app.game import (
    SECRETS,
    ChoiceRejected,
    Meters,
    Run,
    rank,
    rank_note,
    run_points,
    score,
    standings,
    unlocks,
)
from app.stories import Story

from .medals import Standings, finished_runs, medal_name, medals_of_run
from .pictures import frame_view, picture_url, picture_view
from .rare import rare_unlocks
from .schemas import (
    LeaderboardEntry,
    Outcome,
    Result,
    RunView,
    SavedRunSummary,
    StoryName,
    UnlockedSecret,
    debrief_view,
    meters_view,
    money_cap,
)


def save_finished(session: Session, run: Run, story: Story | None) -> str:
    """Save the run and commit. Returns the path of the record that counts."""
    points = score(run.meters)
    record = SavedRun(
        id=run.id,
        user_id=run.user_id,
        path=run.path,
        uptime=run.meters.uptime,
        exposure=run.meters.exposure,
        evidence=run.meters.evidence,
        speed=run.meters.speed,
        score=points,
        rank=rank(points, money_cap(run, story)),
        mode=run.mode,
        story_id=run.story_id,
        finished_at=datetime.now(UTC),
    )
    return save_run(session, record)


def outcome(
    session: Session, user_id: int, run_id: UUID, just_finished: bool = False
) -> Outcome:
    """What this finished run of the user brought. Worked out from all saved runs, so it
    is the same each time. Only the rare unlocks need `just_finished`: they are sent once.
    """
    runs = finished_runs(list_runs(session, user_id))
    unlocked_by, earned_by = unlocks(runs), standings(runs)
    return Outcome(
        points=run_points(runs)[run_id],
        medals=medals_of_run(earned_by, run_id),
        secrets=[
            UnlockedSecret(
                kind=secret.kind,
                id=secret.id,
                name=secret.name,
                url=picture_url(secret.id) if secret.kind == "picture" else None,
            )
            for secret in SECRETS
            if unlocked_by.get(secret.id) == run_id
        ],
        unlocks=rare_unlocks(earned_by, unlocked_by, run_id) if just_finished else [],
    )


# In every view, the story is None if it was removed or the run was live.


def saved_summary(record: SavedRun, story: Story | None) -> SavedRunSummary:
    return SavedRunSummary(
        id=record.id,
        finished_at=record.finished_at,
        story=story_name(record, story),
        mode=record.mode,
        score=record.score,
        rank=record.rank,
        path=record.path,
    )


def saved_view(record: SavedRun, story: Story | None, outcome: Outcome) -> RunView:
    """The result comes from the record. Only the lessons come from the story."""
    replayed = replay(record, story) if story else None
    return RunView(
        id=record.id,
        mode=record.mode,
        status="finished",
        story=story_name(record, story),
        path=record.path,
        meters=meters_view(meters(record)),
        turn=None,
        result=Result(
            score=record.score,
            rank=record.rank,
            rank_note=rank_note(record.score, record.rank),
            points=outcome.points,
            medals=outcome.medals,
            secrets=outcome.secrets,
            unlocks=outcome.unlocks,
            debrief=debrief_view(replayed) if replayed else None,
        ),
    )


def leaderboard_entry(
    row,
    story: Story | None,
    user_id: int,
    standings: Standings,
    unlocked: Collection[str],
) -> LeaderboardEntry:
    """Built field by field, so nothing else about another user's run is sent.

    `user_id`, `standings` and `unlocked` are of the user who asks: what is secret for
    that user stays secret.
    """
    return LeaderboardEntry(
        username=row.username,
        score=row.score,
        rank=row.rank,
        mode=row.mode,
        story=story_name(row, story),
        you=row.user_id == user_id,
        picture=picture_view(row.picture, row.upload_key, unlocked),
        frame=frame_view(row.frame, unlocked),
        medal=medal_name(row.medal, standings),
    )


def story_name(record, story: Story | None) -> StoryName:
    """`record` is a saved run or a row of the leaderboard."""
    return StoryName(id=record.story_id, title=story.title if story else None)


def meters(record: SavedRun) -> Meters:
    return Meters(
        uptime=record.uptime,
        exposure=record.exposure,
        evidence=record.evidence,
        speed=record.speed,
    )


def replay(record: SavedRun, story: Story) -> Run | None:
    """The saved path in the story as it is now, or None if it gives other meters."""
    run = Run(record.id, record.user_id, record.mode, story.id, (story.turns[""],))
    try:
        for turn, option in enumerate(record.path, start=1):
            run = run.choose(turn, option)
            if not run.finished:
                run = run.with_turn(story.turns[run.path])
    except ChoiceRejected:
        return None
    return run if run.meters == meters(record) else None
