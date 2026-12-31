"""The prompt of a live turn (validation spec, from Constrained prompt on)."""

import importlib.util
import random
import sys
from collections import Counter
from uuid import UUID

import pytest
from helpers import make_turn, option

import app.game
from app.game import (
    ADDRESSES,
    LOG_LEVELS,
    MITRE_TECHNIQUES,
    RULES,
    Effects,
    Option,
    RuleError,
    Run,
    Turn,
    TurnRejected,
    validate_turn,
)
from app.prompts import Theme, pick_theme, turn_prompt, turns
from app.stories import load_stories

STORIES = load_stories()
STORY = STORIES["cicd-token-leak"]
THEME = Theme("a test zoo", "cloud storage", "T1530", "a folder is open", "BCA")
USER = 918273645


def run_after(path: str) -> Run:
    """A run that waits for the turn after these choices."""
    run = Run(UUID(int=USER), USER, "live", None, ())
    for number, letter in enumerate(path, start=1):
        run = run.with_turn(STORY.turns[path[: number - 1]]).choose(number, letter)
    return run


def text(prompt) -> str:
    return "\n".join(message["content"] for message in prompt.messages)


def user_text(path: str, errors=()) -> str:
    [system, user] = turn_prompt(run_after(path), THEME, errors).messages
    assert (system["role"], user["role"]) == ("system", "user")
    return user["content"]


# The same rules as the validator


def test_every_rule_has_a_text():
    assert set(turns.RULE_TEXTS) == {*RULES, "turn_format", "turn_number"}


@pytest.mark.parametrize("path", ["", "B", "BC"])
def test_every_prompt_has_all_rules_techniques_and_settings(path):
    prompt = turn_prompt(run_after(path), THEME)
    whole = text(prompt)
    for rule in turns.RULE_TEXTS.values():
        assert rule in whole
    assert set(turns.TECHNIQUE_NOTES) == set(MITRE_TECHNIQUES)
    for id, name in MITRE_TECHNIQUES.items():
        assert f"{id} {name}: {turns.TECHNIQUE_NOTES[id]}" in whole
    assert turns.SETTINGS == (
        "CI/CD pipeline",
        "Kubernetes cluster",
        "cloud storage",
        "public web app",
        "employee identity/SSO",
        "database server",
    )
    for part in (*turns.SETTINGS, *LOG_LEVELS, *ADDRESSES, turns.example_turn()):
        assert part in whole
    assert 0.3 <= prompt.temperature <= 0.5


def test_the_limits_as_the_ai_reads_them():
    limits = turns.RULE_TEXTS["length_limits"]
    for part in (
        "title: at most 7 words and 60 characters",
        "situation: at most 59 words and 400 characters",
        "Option text: at most 14 words and 110 characters",
        "hint: at most 9 words and 70 characters",
        "lesson: at most 29 words and 220 characters",
        "logs: 3 or 4 lines of at most 140 characters",
    ):
        assert part in limits
    assert "from -25 to 25" in turns.RULE_TEXTS["bounded_changes"]
    assert "at least 10 points" in turns.RULE_TEXTS["distinct_options"]


@pytest.mark.parametrize(
    ("name", "value", "expected"),
    [
        *(
            ("WORD_LIMITS", app.game.WORD_LIMITS | {field: 778}, "at most 777 words")
            for field in app.game.WORD_LIMITS
        ),
        *(
            ("MAX_LENGTHS", app.game.MAX_LENGTHS | {field: 777}, "777 characters")
            for field in app.game.MAX_LENGTHS
        ),
        ("LOG_LINES", (6, 7), "6 or 7 lines"),
        ("LOG_LEVELS", ("LOUD", "QUIET"), "a level (LOUD, QUIET)"),
        ("ADDRESSES", ("192.0.2.x", "198.51.100.x"), "are 192.0.2.x and"),
        ("MAX_CHANGE", 33, "from -33 to 33"),
        ("MIN_DIFFERENCE", 13, "at least 13 points"),
        ("MITRE_TECHNIQUES", {"T1078": "Other name"}, "T1078 Other name"),
    ],
)
def test_a_change_in_the_validator_changes_the_prompt(
    name, value, expected, monkeypatch
):
    assert expected not in text(turn_prompt(run_after(""), THEME))
    monkeypatch.setattr(app.game, name, value)
    # A second copy of the module, so that the real one stays as it is.
    spec = importlib.util.spec_from_file_location("turns_copy", turns.__file__)
    copy = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "turns_copy", copy)
    spec.loader.exec_module(copy)
    assert expected in text(copy.turn_prompt(run_after(""), THEME))


# What the prompt asks for


@pytest.mark.parametrize(("path", "letter"), [("", "B"), ("B", "C"), ("BC", "A")])
def test_quality_and_sound_letter(path, letter):
    whole = text(turn_prompt(run_after(path), THEME))
    for part in (
        "One option is clearly the sound decision",
        "It is not the best option on every meter",
        "similar in length and detail",
        "a real advantage and a larger price",
        "follows from the earlier choices",
        "Simple English",
        "in dollars",
        "is invented",
        "no commands, code, attack steps",
        f"Write Turn {len(path) + 1}",
        f"Option {letter} is the sound decision.",
    ):
        assert part.casefold() in " ".join(whole.split()).casefold()
    assert whole.count("is the sound decision.") == 1


def test_the_sound_letter_is_not_in_a_repr():
    assert "BCA" not in repr(THEME)
    assert "sound" not in repr(turn_prompt(run_after(""), THEME))


# The story so far


def test_prompt_of_turn_1():
    content = user_text("")
    assert "a test zoo" in content
    assert "a folder is open (T1530)" in content
    assert "uptime 95, exposure 10, evidence 50, speed 50" in content
    assert "The player chose" not in content


def test_prompt_of_turn_2_after_choice_b():
    run, first = run_after("B"), STORY.turns[""]
    content = user_text("B")
    a, b, c = first.options
    for part in (first.title, first.situation, *first.logs, a.text, c.text):
        assert part in content
    assert f"The player chose: {b.text}\nWhat came of it: {b.lesson}" in content
    assert a.lesson not in content
    assert c.lesson not in content
    m = run.meters
    assert m != app.game.START
    assert (
        f"uptime {m.uptime}, exposure {m.exposure}, evidence {m.evidence}, speed {m.speed}"
    ) in content


def test_prompt_of_turn_3_has_both_turns_in_order():
    content = user_text("BC")
    first, second = STORY.turns[""], STORY.turns["B"]
    assert content.index(first.situation) < content.index(second.situation)
    assert f"The player chose: {second.options[2].text}" in content


def test_same_input_same_prompt():
    errors = (RuleError("trade_off", "options.B", "improves no meter"),)
    one, two = (turn_prompt(run_after("B"), THEME, errors) for _ in range(2))
    assert (one.messages, one.schema) == (two.messages, two.schema)


def test_nothing_about_the_player():
    # A run knows its player only by number, and no name can be given to the prompt.
    for path in ("", "B", "BC"):
        prompt = text(turn_prompt(run_after(path), THEME))
        assert str(USER) not in prompt
        assert str(UUID(int=USER)) not in prompt


# After a rejected turn


def test_retry_names_the_broken_rules():
    bad = make_turn("title", "one two three four five six seven eight nine")
    bad["options"][1] = option("B", "Rotate one secret key", 10, -10, 5, 5)
    with pytest.raises(TurnRejected) as caught:
        validate_turn(bad, 2)
    errors = caught.value.errors
    assert {error.rule for error in errors} == {"length_limits", "trade_off"}
    content = user_text("B", errors)
    for error in errors:
        assert f"- {error.rule} ({error.path}): {error.message}" in content
    assert "length_limits (title): must be under 8 words" in content
    assert bad["title"] not in content
    assert bad["situation"] not in content
    assert "rejected" not in user_text("B")


def test_only_ten_short_errors_are_added():
    errors = [RuleError("safe_ip", f"logs.{i}", "x" * 500) for i in range(12)]
    lines = [line for line in user_text("", errors).splitlines() if "safe_ip" in line]
    assert len(lines) == 10
    assert {len(line) for line in lines} == {len("- ") + 200}


# Themes


def test_the_incidents_use_every_setting_and_technique():
    assert {setting for setting, _, _ in turns.INCIDENTS} == set(turns.SETTINGS)
    assert {id for _, id, _ in turns.INCIDENTS} == set(MITRE_TECHNIQUES)
    assert len(set(turns.INCIDENTS)) == len(set(turns.COMPANIES)) == 12


def test_no_company_or_incident_of_a_stored_story():
    intros = " ".join(story.intro for story in STORIES.values()).casefold()
    for company in turns.COMPANIES:
        assert company.split(maxsplit=1)[1] not in intros
    # The subjects of the three stories. A new story needs its own words here.
    assert set(STORIES) == {"cicd-token-leak", "mailbox-takeover", "ransomware-clinic"}
    lists = f"{turns.COMPANIES} {turns.INCIDENTS}".casefold()
    for subject in ("clinic", "file server", "parcel", "mailbox", "shop", "supplier p"):
        assert subject not in lists
    assert ("CI/CD pipeline", "T1552") not in [i[:2] for i in turns.INCIDENTS]


def test_a_fixed_random_source_gives_a_fixed_theme():
    themes = [pick_theme(random.Random(7)) for _ in range(2)]
    assert themes[0] == themes[1]
    assert themes[0].sound == themes[1].sound
    assert len({pick_theme(random.Random(seed)) for seed in range(50)}) > 40


def test_the_sound_letter_is_spread_evenly_and_never_the_same_three_times():
    assert len(turns.SOUND) == len(set(turns.SOUND)) == 24
    for number in range(3):
        assert Counter(s[number] for s in turns.SOUND) == {"A": 8, "B": 8, "C": 8}
    rng = random.Random(1)
    picked = [pick_theme(rng).sound for _ in range(1000)]
    assert not {"AAA", "BBB", "CCC"} & set(picked)
    for number in range(3):
        counts = Counter(s[number] for s in picked)
        assert all(270 <= counts[letter] <= 400 for letter in "ABC")


# Schema


def fits(value, schema) -> bool:
    """A small check of the few words of JSON Schema that the prompt uses."""
    kinds = {"object": dict, "array": list, "string": str, "integer": int}
    if type(value) is not kinds[schema["type"]]:
        return False
    if "enum" in schema and value not in schema["enum"]:
        return False
    if schema["type"] == "array":
        return all(fits(item, schema["items"]) for item in value)
    if schema["type"] == "object":
        assert schema["additionalProperties"] is False
        return set(value) == set(schema["required"]) and all(
            fits(value[name], part) for name, part in schema["properties"].items()
        )
    return True


@pytest.mark.parametrize("path", ["", "B", "BC"])
def test_schema_has_the_fields_of_a_turn(path):
    schema = turn_prompt(run_after(path), THEME).schema
    part = schema["properties"]["options"]["items"]
    for model, found in (
        (Turn, schema),
        (Option, part),
        (Effects, part["properties"]["effects"]),
    ):
        fields = list(model.model_fields)
        assert list(found["properties"]) == found["required"] == fields
    assert schema["properties"]["turn"]["enum"] == [len(path) + 1]
    assert schema["properties"]["mitre"]["enum"] == list(MITRE_TECHNIQUES)


def test_all_stored_turns_fit_the_schema():
    checked = 0
    for story in STORIES.values():
        for path, turn in story.turns.items():
            schema = turns.turn_schema(len(path) + 1)
            data = turn.model_dump(mode="json")
            assert fits(data, schema)
            assert not fits(data | {"extra": 1}, schema)
            checked += 1
    assert checked == 39
