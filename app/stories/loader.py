"""Loads the offline stories (validation spec, Offline story rules)."""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from itertools import product
from pathlib import Path
from types import MappingProxyType

from app.game import RANK_CAPS, RuleError, Turn, TurnRejected, validate_turn

STORIES = Path(__file__).parent
FIELDS = ("title", "intro", "turns", "money")
# The choices that lead to each turn: "", "A" to "C", "AA" to "CC".
PATHS = ["".join(choices) for n in range(3) for choices in product("ABC", repeat=n)]
FULL_PATHS = {"".join(choices) for choices in product("ABC", repeat=3)}


@dataclass(frozen=True)
class Story:
    id: str
    title: str
    intro: str
    turns: Mapping[str, Turn]  # by the choices so far, such as "AB"
    # The full paths on which money is "lost" or "at_risk". Optional in the file.
    money: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))


class StoryRejected(Exception):
    """At least one story breaks a rule. Every error path starts with the story ID."""

    def __init__(self, errors: list[RuleError]):
        super().__init__("\n".join(f"{e.rule} ({e.path}): {e.message}" for e in errors))
        self.errors = errors


def load_stories(folder: Path = STORIES) -> dict[str, Story]:
    """Every story in the folder by ID, or StoryRejected if any of them is bad."""
    stories = {}
    errors = []
    for file in sorted(folder.glob("*.json")):
        try:
            stories[file.stem] = parse_story(file.stem, file.read_text("utf-8"))
        except StoryRejected as rejected:
            errors += rejected.errors
    if errors:
        raise StoryRejected(errors)
    return stories


def parse_story(id: str, text: str) -> Story:
    """Return the story, or raise StoryRejected with every problem in it."""
    try:
        data = json.loads(text)
    except ValueError as error:
        raise StoryRejected(
            [RuleError("story_format", id, f"invalid JSON: {error}")]
        ) from error
    if not isinstance(data, dict):
        raise StoryRejected([RuleError("story_format", id, "must be a JSON object")])

    errors = [
        RuleError("story_format", f"{id}.{name}", "is not a story field")
        for name in data
        if name not in FIELDS
    ]
    for name in ("title", "intro"):
        value = data.get(name)
        if not isinstance(value, str) or not value.strip():
            errors.append(
                RuleError("story_format", f"{id}.{name}", "must be text, not blank")
            )

    turns = {}
    raw_turns = data.get("turns")
    if isinstance(raw_turns, dict):
        turns = check_turns(id, raw_turns, errors)
    else:
        errors.append(RuleError("story_format", f"{id}.turns", "must be an object"))

    money = data.get("money", {})
    errors += money_errors(id, money)

    if errors:
        raise StoryRejected(errors)
    return Story(
        id,
        data["title"],
        data["intro"],
        MappingProxyType(turns),
        MappingProxyType(money),
    )


def money_errors(id: str, money: object) -> list[RuleError]:
    if not isinstance(money, dict):
        return [RuleError("story_format", f"{id}.money", "must be an object")]
    errors = []
    for path, result in money.items():
        where = f'{id}.money["{path}"]'
        if path not in FULL_PATHS:
            errors.append(RuleError("story_format", where, "is not a full path"))
        if not isinstance(result, str) or result not in RANK_CAPS:
            message = f"must be one of {', '.join(RANK_CAPS)}"
            errors.append(RuleError("story_format", where, message))
    return errors


def check_turns(id: str, raw_turns: dict, errors: list[RuleError]) -> dict[str, Turn]:
    """The valid turns. Adds every problem to errors."""
    for path in raw_turns:
        if path not in PATHS:
            where = f'{id}.turns["{path}"]'
            errors.append(RuleError("story_tree", where, "is not a branch of a story"))

    turns = {}
    for path in PATHS:
        where = f'{id}.turns["{path}"]'
        if path not in raw_turns:
            errors.append(RuleError("story_tree", where, "is missing"))
            continue
        try:
            turns[path] = validate_turn(raw_turns[path], expected_turn=len(path) + 1)
        except TurnRejected as rejected:
            for error in rejected.errors:
                full_path = f"{where}.{error.path}" if error.path else where
                errors.append(error._replace(path=full_path))
    return turns
