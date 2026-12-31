"""The story map of one user, worked out from saved runs (story-map spec).

It holds only what the user has reached. The page draws the rest by itself.
"""

from collections.abc import Iterable, Mapping

from app.game import FinishedRun
from app.stories import Story

from .schemas import Ending, Situation, StoryMap, StoryProgress


def story_map(runs: Iterable[FinishedRun], stories: Mapping[str, Story]) -> StoryMap:
    """`runs` are one user's, oldest first, so the newest run of a path wins."""
    found: dict[str, dict[str, FinishedRun]] = {id: {} for id in stories}
    for run in runs:
        if run.story_id in found:  # not a live run, and not a removed story
            found[run.story_id][run.path] = run
    return StoryMap(
        stories=[story_progress(story, found[story.id]) for story in stories.values()]
    )


def story_progress(story: Story, found: Mapping[str, FinishedRun]) -> StoryProgress:
    """`found` are the runs that count, by path."""
    reached = sorted({path[:length] for path in found for length in (1, 2)})
    return StoryProgress(
        id=story.id,
        title=story.title,
        situations=[
            Situation(
                path=path,
                option=chosen_text(story, path),
                title=story.turns[path].title,
            )
            for path in reached
        ],
        endings=[
            Ending(
                path=path,
                option=chosen_text(story, path),
                score=run.score,
                rank=run.rank,
            )
            for path, run in sorted(found.items())
        ],
    )


def chosen_text(story: Story, path: str) -> str:
    """The text of the last option of this path."""
    options = story.turns[path[:-1]].options
    return next(option.text for option in options if option.id == path[-1])
