"""Turn rules of the validation spec. Each test changes one valid turn."""

import json

import pytest
from helpers import LOG, make_turn, option
from pydantic import ValidationError

from app.game import (
    MAX_LENGTHS,
    MITRE_TECHNIQUES,
    TurnRejected,
    parse_turn,
    validate_turn,
)
from app.stories import load_stories


def changes(*values: int) -> dict:
    return option("A", "x", *values)["effects"]


def words(count: int, characters: int = 0) -> str:
    return " ".join(["word"] * count).ljust(characters, "x")


def rejected(data: object, expected_turn: int = 2) -> set[str]:
    """The names of the broken rules. Fails if the turn is accepted."""
    with pytest.raises(TurnRejected) as caught:
        validate_turn(data, expected_turn)
    return {error.rule for error in caught.value.errors}


def rejected_text(text: str) -> set[str]:
    with pytest.raises(TurnRejected) as caught:
        parse_turn(text, 2)
    return {error.rule for error in caught.value.errors}


# Reject bad turns


def test_valid_turn_is_unchanged():
    turn = make_turn()
    assert validate_turn(turn, 2).model_dump(mode="json") == turn
    assert parse_turn(json.dumps(turn), 2) == validate_turn(turn, 2)


def test_accepted_turn_cannot_be_changed():
    with pytest.raises(ValidationError):
        validate_turn(make_turn(), 2).options[0].effects.uptime = 25


@pytest.mark.parametrize(
    ("path", "value", "rule"),
    [
        ("options", make_turn()["options"][:2], "turn_format"),
        ("options.0.effects.speed", 26, "bounded_changes"),
        ("logs.1", "[02:44:19] ALERT net: sent to 185.220.101.44:443", "safe_ip"),
        ("mitre", "T9999", "mitre_technique"),
        ("options.1.effects", changes(10, -10, 5, 5), "trade_off"),
        ("options.1.effects", changes(-10, 10, -5, -5), "trade_off"),
    ],
)
def test_check_9_bad_ai_turns(path, value, rule):
    assert rejected(make_turn(path, value)) == {rule}


def test_several_broken_rules():
    turn = make_turn("options.1.effects", changes(10, -10, 5, 5))
    turn["title"] = words(8)
    with pytest.raises(TurnRejected) as caught:
        validate_turn(turn, 2)
    places = {(error.rule, error.path) for error in caught.value.errors}
    assert places == {("length_limits", "title"), ("trade_off", "options.B")}
    assert "trade_off (options.B): worsens no meter" in str(caught.value)


def test_broken_format_hides_other_rules():
    turn = make_turn("mitre", "T1059")
    del turn["title"]
    assert rejected(turn) == {"turn_format"}


# Turn format


@pytest.mark.parametrize(
    "field", ["turn", "title", "mitre", "situation", "logs", "options"]
)
def test_missing_turn_field(field):
    turn = make_turn()
    del turn[field]
    assert rejected(turn) == {"turn_format"}


@pytest.mark.parametrize("field", ["id", "text", "hint", "effects", "lesson"])
def test_missing_option_field(field):
    turn = make_turn()
    del turn["options"][1][field]
    assert rejected(turn) == {"turn_format"}


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("options.0.lesson", ""),
        ("options.0.lesson", "   "),
        ("logs.0", " "),
        ("options.0.lesson", "\u200b"),  # nobody can see it
        ("title", " \u2060\0 "),
        ("title", "Leak \ud83d now"),  # half of an emoji
        ("options.0.effects.uptime", 10.5),
        ("options.0.effects.uptime", "10"),
        ("options.0.effects.uptime", True),
        ("turn", "2"),
        ("severity", "SEV-1"),
        ("options.0.effects.cost", 5),
    ],
)
def test_wrong_value_or_extra_field(path, value):
    assert rejected(make_turn(path, value)) == {"turn_format"}


@pytest.mark.parametrize("ids", ["BAC", "AAC", "ABD", "ABCD"])
def test_wrong_option_ids(ids):
    options = [option(id, f"Text {i}", 10, 10, 0, i * 5) for i, id in enumerate(ids)]
    assert rejected(make_turn("options", options)) == {"turn_format"}


@pytest.mark.parametrize("text", ["", "not json", "[]", "null", "[" * 200_000])
def test_text_is_not_a_json_turn(text):
    assert rejected_text(text) == {"turn_format"}


# Code fence


@pytest.mark.parametrize(
    "fence", ["```\n{}\n```", "```json\n{}\n```", "\n```json\r\n{}\r\n```\n"]
)
def test_fenced_turn(fence):
    text = fence.replace("{}", json.dumps(make_turn(), indent=2))
    assert parse_turn(text, 2) == validate_turn(make_turn(), 2)


@pytest.mark.parametrize(
    "fence",
    [
        "Here is the turn:\n```json\n{}\n```",
        "```json\n{}\n```\nGood luck!",
        "```json\n{}",
        "{}\n```",
        "```\n```json\n{}\n```\n```",
        "```python\n{}\n```",
    ],
)
def test_bad_fence(fence):
    assert rejected_text(fence.replace("{}", json.dumps(make_turn()))) == {
        "turn_format"
    }


def test_json_in_a_fence_is_not_repaired():
    trailing_comma = json.dumps(make_turn())[:-1] + ",}"
    assert rejected_text(f"```json\n{trailing_comma}\n```") == {"turn_format"}


# Turn number


@pytest.mark.parametrize("number", [1, 2, 3])
def test_expected_turn_number(number):
    assert validate_turn(make_turn("turn", number), number).turn == number


@pytest.mark.parametrize(
    ("number", "expected"), [(3, 2), (0, 1), (4, 3), (0, 0), (4, 4)]
)
def test_wrong_turn_number(number, expected):
    assert rejected(make_turn("turn", number), expected) == {"turn_number"}


# Length limits


def test_longest_allowed_turn():
    turn = make_turn("title", words(7, 60))
    turn["situation"] = words(59, 400)
    turn["logs"] = [LOG.ljust(140, "x")] * 4
    for i, item in enumerate(turn["options"]):
        item["text"] = f"{i} {words(17, 108)}"
        item["hint"] = words(12, 70)
        item["lesson"] = words(40, 220)
    validate_turn(turn, 2)
    lengths = {"title": 60, "situation": 400, "text": 110, "hint": 70, "lesson": 220}
    assert MAX_LENGTHS == lengths | {"log": 140}
    assert {field: len(turn["options"][0][field]) for field in ("text", "hint")} == {
        "text": 110,
        "hint": 70,
    }


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("title", words(8)),
        ("situation", words(60)),
        ("options.2.text", words(19)),
        ("options.2.hint", words(13)),
        ("options.2.lesson", words(41)),
        ("logs", [LOG] * 2),
        ("logs", [LOG] * 5),
        ("logs.0", LOG.ljust(141, "x")),
    ],
)
def test_over_a_length_limit(path, value):
    assert rejected(make_turn(path, value)) == {"length_limits"}


@pytest.mark.parametrize(
    ("path", "limit"),
    [
        ("title", 7),
        ("situation", 59),
        ("options.1.text", 18),
        ("options.1.hint", 12),
        ("options.1.lesson", 40),
    ],
)
def test_one_word_too_many_names_the_count_and_the_limit(path, limit):
    validate_turn(make_turn(path, words(limit)), 2)
    with pytest.raises(TurnRejected) as caught:
        validate_turn(make_turn(path, words(limit + 1)), 2)
    [error] = caught.value.errors
    assert error.rule == "length_limits"
    assert error.path == path.replace(".1.", ".B.")
    assert error.message == f"{limit + 1} words, at most {limit}"


def test_a_rejection_holds_the_turn_only_if_its_format_is_right():
    turn = make_turn("title", words(8))
    with pytest.raises(TurnRejected) as caught:
        validate_turn(turn, 2)
    assert caught.value.turn.model_dump(mode="json") == turn
    for bad in (json.dumps(turn | {"extra": 1}), "no JSON"):
        with pytest.raises(TurnRejected) as caught:
            parse_turn(bad, 2)
        assert caught.value.turn is None


@pytest.mark.parametrize(
    ("path", "limit"),
    [
        ("title", 60),
        ("situation", 400),
        ("options.2.text", 110),
        ("options.2.hint", 70),
        ("options.2.lesson", 220),
    ],
)
def test_few_words_but_too_many_characters(path, limit):
    validate_turn(make_turn(path, words(3, limit)), 2)
    with pytest.raises(TurnRejected) as caught:
        validate_turn(make_turn(path, words(3, limit + 1)), 2)
    [error] = caught.value.errors
    assert error.rule == "length_limits"
    assert error.message == f"{limit + 1} characters, at most {limit}"


# Log line pattern


@pytest.mark.parametrize(
    "line",
    [
        "CRIT aws-iam: message",
        "[02:44:12] aws-iam: message",
        "[02:44:12] CRIT : message",
        "[02:44:12] CRIT message without a source",
        "[02:44:12] CRIT aws-iam:",
        "[02:44:12] CRIT aws-iam: ",
        "[02:44:12] CRIT aws-iam: \u200b",
        "[02:44:12] DEBUG aws-iam: message",
        "[02:44:12] crit aws-iam: message",
        "[25:61:00] CRIT aws-iam: message",
        "[24:00:00] CRIT aws-iam: message",
        "[02:44:25] INFO backup job: bucket being read",
        "[02:44:12] CRIT aws-iam: first line\nsecond line",
    ],
)
def test_bad_log_line(line):
    assert rejected(make_turn("logs.0", line)) == {"log_line"}


# Safe IP addresses

TEXT_PATHS = [
    "title",
    "situation",
    "options.1.text",
    "options.1.hint",
    "options.1.lesson",
]


@pytest.mark.parametrize("path", TEXT_PATHS)
def test_ip_address_in_any_text(path):
    validate_turn(make_turn(path, "Block 203.0.113.7 now"), 2)
    assert rejected(make_turn(path, "Block 185.220.101.44 now")) == {"safe_ip"}


@pytest.mark.parametrize(
    "text",
    [
        "from 203.0.113.0 and 198.51.100.255.",
        "to 198.51.100.20:443",
        "at 02:44:12 on version 1.29.3",
        "read arn:aws:s3:::env-backups",
        "used arn:aws:iam::123456789012:role/ci",
        "called std::string and a :: b",
        "read arn:aws:s3:::db01",
        "on 2026-12-31",
        "file 2026-12-31-02-44",
        "file 12-31-02-44",
        "from runner-07-02",
        "call 555-01-42",
        "paid 60,000 dollars",
        "in 5-10-15 minutes",
        "see the 3 dots",
        "a row of 1-2-3-4-5",
    ],
)
def test_allowed_text(text):
    validate_turn(make_turn("logs.0", f"[02:44:12] CRIT net: {text}"), 2)


@pytest.mark.parametrize(
    "address",
    [
        "185.220.101.44:443",
        "185.220.101.44.",
        "...185.220.101.44",
        "10.0.0.5",
        "192.0.2.1",
        "203.0.113.999",
        "1203.0.113.7",
        "185.220.101[.]44",
        "185[dot]220(DOT)101(.)44",
        "203.0.113[.]7",
        "2001:db8::1",
        "2001:db8::1.",
        "2001:db8::1: denied",
        "2001:db8::",
        "[2001:db8::1]:443",
        "::ffff:203.0.113.7",
        "185.220.\u200b101.44",
        "\uff11\uff18\uff15.220.101.44",
        "185\uff0e220\uff0e101\uff0e44",
        "185\u3002220\u3002101\u300244",
        "203.0.\u200b113.7",
        "src:2001:db8::1",
        "peer:2001:db8::1.",
        "ip-10-0-3-17",
        "ip-10-0-3-17.ec2.internal:443",
        "ec2-185-220-101-44",
        "10_0_3_17",
        "10-0_3-17",
        "ip-203-0-113-7",
        "ip-10-0-\u200b3-17",
        "185 dot 220",
        "185 dot 220 dot 101 dot 44",
        "185 DOT  220",
        "203 dot 0 dot 113 dot 7",
    ],
)
def test_unsafe_address(address):
    line = f"[02:44:12] CRIT net: from {address}"
    assert rejected(make_turn("logs.0", line)) == {"safe_ip"}


def test_every_stored_turn_passes():
    turns = [turn for story in load_stories().values() for turn in story.turns.values()]
    assert len(turns) == 39
    for turn in turns:
        validate_turn(turn.model_dump(mode="json"), turn.turn)


# Allowed MITRE techniques


def test_allowed_techniques():
    allowed = {
        "T1078",
        "T1190",
        "T1195",
        "T1552",
        "T1530",
        "T1567",
        "T1486",
        "T1496",
    } | {"T1566"}
    assert set(MITRE_TECHNIQUES) == allowed
    for technique in allowed:
        validate_turn(make_turn("mitre", technique), 2)


@pytest.mark.parametrize(
    "technique", ["T1059", "T1552.001", "T1566.002", "t1530", "T1530 "]
)
def test_other_technique(technique):
    assert rejected(make_turn("mitre", technique)) == {"mitre_technique"}


# Bounded changes


@pytest.mark.parametrize("change", [-25, 25])
def test_largest_change(change):
    turn = validate_turn(make_turn("options.0.effects.evidence", change), 2)
    assert turn.options[0].effects.evidence == change


@pytest.mark.parametrize("change", [-26, 26])
def test_change_too_large(change):
    assert rejected(make_turn("options.0.effects.evidence", change)) == {
        "bounded_changes"
    }


# Real trade-off


@pytest.mark.parametrize(
    "values",
    [
        (10, -10, 5, 5),  # improves every meter
        (-10, 10, -5, -5),  # ruins every meter
        (10, 0, 0, 0),  # no downside
        (0, -10, 0, 0),  # no downside: lower exposure is better
        (0, 10, 0, 0),  # no upside
        (0, 0, 0, 0),
    ],
)
def test_no_trade_off(values):
    turn = make_turn("options.0.effects", changes(*values))
    turn["options"][1]["effects"] = changes(25, 25, 0, 0)
    turn["options"][2]["effects"] = changes(-25, -25, 0, 0)
    assert rejected(turn) == {"trade_off"}


# Distinct options


def test_repeated_text():
    turn = make_turn("options.2.text", make_turn()["options"][0]["text"])
    assert rejected(turn) == {"distinct_options"}


def test_same_text_in_another_case():
    turn = make_turn("options.0.text", "Revoke the role")
    turn["options"][1]["text"] = "revoke  the ROLE"
    assert rejected(turn) == {"distinct_options"}


def test_same_text_with_an_invisible_character():
    text = make_turn()["options"][0]["text"]
    turn = make_turn("options.2.text", f"{text}\u200b")
    assert rejected(turn) == {"distinct_options"}


def test_nearly_equal_effects():
    turn = make_turn("options.0.effects", changes(10, 10, 0, 0))
    turn["options"][1]["effects"] = changes(19, 1, 9, -9)
    assert rejected(turn) == {"distinct_options"}
    turn["options"][1]["effects"] = changes(20, 1, 9, -9)
    validate_turn(turn, 2)
