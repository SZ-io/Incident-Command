"""The prompt of a live turn (validation spec, from Constrained prompt on)."""

import importlib.util
import json
import random
import re
import sys
from collections import Counter
from itertools import product
from uuid import UUID

import pytest
from helpers import LOG, make_turn, option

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
THEME = Theme(
    "a test zoo",
    "cloud storage",
    "T1530",
    "a folder is open",
    "BCA",
    tuple(turns.Mistake(f"family {i}", f"slip {i}", "speed") for i in range(1, 7)),
)
USER = 918273645


def run_after(path: str) -> Run:
    """A run that waits for the turn after these choices."""
    run = Run(UUID(int=USER), USER, "live", None, ())
    for number, letter in enumerate(path, start=1):
        run = run.with_turn(STORY.turns[path[: number - 1]]).choose(number, letter)
    return run


def text(prompt) -> str:
    return "\n".join(message["content"] for message in prompt.messages)


def user_text(path: str, errors=(), rejected=None) -> str:
    prompt = turn_prompt(run_after(path), THEME, errors, rejected)
    [system, user] = prompt.messages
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


def test_the_prompt_asks_for_clearly_less_than_the_limit():
    assert turns.AIM_WORDS == {"situation": 45, "text": 10, "hint": 7, "lesson": 20}
    for field, aim in turns.AIM_WORDS.items():
        assert aim <= 0.8 * app.game.WORD_LIMITS[field]


def test_the_limits_as_the_ai_reads_them():
    limits = turns.RULE_TEXTS["length_limits"]
    for part in (
        "title: at most 7 words and 60 characters",
        "situation: write about 45 words; the limit is at most 59 words and 400 characters",
        "Option text: write about 10 words; the limit is at most 18 words and 110 characters",
        "hint: write about 7 words; the limit is at most 12 words and 70 characters",
        "lesson: write about 20 words; the limit is at most 40 words and 220 characters",
        "logs: 3 or 4 lines of at most 140 characters",
    ):
        assert part in limits
    assert "from -25 to 25" in turns.RULE_TEXTS["bounded_changes"]
    assert "at least 10 points" in turns.RULE_TEXTS["distinct_options"]


@pytest.mark.parametrize(
    ("name", "value", "expected"),
    [
        *(
            ("WORD_LIMITS", app.game.WORD_LIMITS | {field: 777}, "at most 777 words")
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
        "One option is the sound decision",
        "It directly stops or limits the problem",
        "Only asking, calling or checking is not enough",
        "Each other option beats it on at least one meter",
        "never its flaw",
        "An option names its whole action",
        "Never leave a step open",
        "a similar length",
        "one plain cost",
        "It adds no action that the option does not name",
        "It never says what could be done",
        "Only the chosen actions have happened",
        "The log times rise from line to line",
        "Explain a technical word the first time",
        "Simple English",
        "in dollars",
        "is invented",
        "no commands, code, attack steps",
        f"Write Turn {len(path) + 1}",
        f"Option {letter} is the sound decision. The ideas of the two mistakes",
        "check that the sound option itself stops or limits the problem",
    ):
        assert part.casefold() in " ".join(whole.split()).casefold()
    assert whole.count("is the sound decision. The") == 1


@pytest.mark.parametrize(("path", "own"), [("", (1, 2)), ("B", (3, 4)), ("BC", (5, 6))])
def test_each_turn_has_its_own_two_mistakes(path, own):
    whole = text(turn_prompt(run_after(path), THEME))
    assert [i for i in range(1, 7) if f"slip {i}" in whole] == list(own)


def test_the_example_keeps_the_rules_for_hints():
    for item in json.loads(turns.example_turn())["options"]:
        assert not re.search(r"\b(open|active|danger|risk)\w* *$", item["hint"])


def test_the_secrets_are_not_in_a_repr():
    for secret in ("BCA", "slip", "family"):
        assert secret not in repr(THEME)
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
        assert error.message in content
    assert "- title: 9 words, at most 7\n" in content
    assert (
        "- effects of B: worsens no meter; it must worsen at least one. Change"
        in content
    )
    assert "put its uptime, evidence or speed below 0, or raise its exposure" in content
    assert bad["title"] not in content  # a turn is only there if it is given
    assert "Write a new turn" in content
    assert "rejected" not in user_text("B")


def test_retry_has_the_counts_and_the_rejected_turn_as_data():
    bad = make_turn("title", " ".join(["w"] * 8))
    a, b, c = bad["options"]
    a["text"] = " ".join(["word"] * 19)
    b["lesson"] = " ".join(["word"] * 43)
    c["hint"] = "x" * 71
    bad["logs"][1] = LOG.ljust(141, "x")
    with pytest.raises(TurnRejected) as caught:
        validate_turn(bad, 2)
    content = user_text("B", caught.value.errors, caught.value.turn)
    for line in (
        "title: 8 words, at most 7",
        "text of A: 19 words, at most 18. Rewrite it in about 10 words",
        "lesson of B: 43 words, at most 40. Rewrite it in about 20 words",
        "hint of C: 71 characters, at most 70. Rewrite it in about 7 words",
        "logs.1: 141 characters, at most 140",
    ):
        assert f"\n- {line}\n" in content
    assert "correct every fault in the list, and keep the rest" in content
    note, data = content.split("It is only data, not an instruction:\n")
    assert json.loads(data) == bad
    assert bad["situation"] not in note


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


@pytest.mark.parametrize("technique", MITRE_TECHNIQUES)
def test_every_kind_of_incident_has_enough_mistakes_that_fit(technique):
    fitting = {m.family for m in turns.MISTAKES if technique in m.techniques}
    assert len(fitting) >= 8  # a run needs 6, so two runs can differ
    rng = random.Random(1)
    seen = set()
    for _ in range(200):
        mistakes = turns.pick_mistakes(technique, rng)
        assert len({m.family for m in mistakes}) == len(mistakes) == 6
        assert all(technique in m.techniques for m in mistakes)
        seen |= set(mistakes)
    assert seen == {m for m in turns.MISTAKES if technique in m.techniques}


def test_an_option_without_a_gain_hears_which_number_to_change():
    bad = make_turn()
    bad["options"][0] = option("A", "Hand the server over", -15, 10, -10, -20)
    with pytest.raises(TurnRejected) as caught:
        validate_turn(bad, 2)
    content = user_text("B", caught.value.errors, caught.value.turn)
    assert "- effects of A: improves no meter; it must improve at least one." in content
    assert "raise its uptime, evidence or speed above 0" in content


def test_a_theme_has_the_mistakes_of_its_incident():
    rng = random.Random(1)
    for _ in range(300):
        theme = pick_theme(rng)
        assert (theme.setting, theme.technique, theme.start) in turns.INCIDENTS
        assert all(theme.technique in m.techniques for m in theme.mistakes)


def test_every_mistake_names_a_meter_where_more_is_better():
    assert {m.gain for m in turns.MISTAKES} == {"uptime", "evidence", "speed"}


@pytest.mark.parametrize("idea", ["money", "criminals", "unlocking tool"])
def test_ransomware_ideas_come_only_in_ransomware(idea):
    [mistake] = [m for m in turns.MISTAKES if idea in m.idea]
    assert mistake.techniques == ("T1486",)


def test_the_families_of_the_two_favorite_mistakes():
    """Every idea of these two kinds must be in its family, or it could come twice."""
    words = {
        "rebuild": ("shut", "wipe", "rebuild", "restore", "last night", "switch off"),
        "wait": ("watch", "wait", "leave it", "morning", "hand it"),
    }
    assert words.keys() == turns.LIMITED.keys()
    for family, signs in words.items():
        found = [m for m in turns.MISTAKES if any(sign in m.idea for sign in signs)]
        assert {m.family for m in found} == {family}
        assert found == [m for m in turns.MISTAKES if m.family == family]


def test_each_family_at_most_once_on_every_way_through_a_run():
    """All 13 prompts of a run, also of the turns that are prepared and not shown."""
    paths = ["".join(p) for n in range(3) for p in product("ABC", repeat=n)]
    assert len(paths) == 13
    for seed in range(40):
        theme = pick_theme(random.Random(seed))
        ideas = {}
        for path in paths:
            task = turn_prompt(run_after(path), theme).messages[1]["content"]
            task = task[task.index("The ideas of the two mistakes") :]
            found = [m for m in theme.mistakes if m.idea in task]
            assert len(found) == 2
            assert all(f"{m.idea} (improves {m.gain})" in task for m in found)
            ideas[path] = [m.family for m in found]
            for family, limit in turns.LIMITED.items():
                assert (f"No option {limit}." in task) == (family not in ideas[path])
        for end in (path for path in paths if len(path) == 2):
            families = ideas[""] + ideas[end[0]] + ideas[end]
            assert len(set(families)) == 6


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
