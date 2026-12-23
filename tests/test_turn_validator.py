"""Turn rules of the validation spec. Each test changes one valid turn."""

import json

import pytest
from pydantic import ValidationError

from app.game import MITRE_TECHNIQUES, TurnRejected, parse_turn, validate_turn

LOG = "[02:44:12] CRIT aws-iam: s3:ListBuckets from role/ci-runner-prod"


def option(id: str, text: str, *changes: int) -> dict:
    meters = ("uptime", "exposure", "evidence", "speed")
    return {
        "id": id,
        "text": text,
        "hint": "stops the leak · releases stop",
        "effects": dict(zip(meters, changes, strict=True)),
        "lesson": "Stops the leak, but pauses releases.",
    }


def make_turn(path: str = "", value: object = None) -> dict:
    """A valid Turn 2, with the value at a path such as "options.1.hint" replaced."""
    turn = {
        "turn": 2,
        "title": "CI/CD token leak",
        "mitre": "T1530",
        "situation": "The attacker listed your S3 buckets. Release queues are backing up.",
        "logs": [
            LOG,
            "[02:44:19] ALERT net-egress: 42 MB outbound to 203.0.113.7:443",
            "[23:59:59] INFO backup-job: env-backups bucket being read",
        ],
        "options": [
            option("A", "Revoke the IAM role and pause all pipelines", -10, -20, 0, 10),
            option("B", "Rotate one secret key, keep jobs running", 5, 10, 0, -5),
            option("C", "Make the role read-only and watch", 0, -5, 15, -15),
        ],
    }
    if path:
        *parents, last = [int(key) if key.isdigit() else key for key in path.split(".")]
        target = turn
        for key in parents:
            target = target[key]
        target[last] = value
    return turn


def changes(*values: int) -> dict:
    return option("A", "x", *values)["effects"]


def words(count: int) -> str:
    return " ".join(["word"] * count)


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
    turn = make_turn("title", words(7))
    turn["situation"] = words(59)
    turn["logs"] = [LOG.ljust(160, "x")] * 4
    for i, item in enumerate(turn["options"]):
        item["text"] = f"{i} {words(13)}"
        item["hint"] = words(9)
        item["lesson"] = words(29)
    validate_turn(turn, 2)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        ("title", words(8)),
        ("situation", words(60)),
        ("options.2.text", words(15)),
        ("options.2.hint", words(10)),
        ("options.2.lesson", words(30)),
        ("logs", [LOG] * 2),
        ("logs", [LOG] * 5),
        ("logs.0", LOG.ljust(161, "x")),
    ],
)
def test_over_a_length_limit(path, value):
    assert rejected(make_turn(path, value)) == {"length_limits"}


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
    ],
)
def test_unsafe_address(address):
    line = f"[02:44:12] CRIT net: from {address}"
    assert rejected(make_turn("logs.0", line)) == {"safe_ip"}


# Allowed MITRE techniques


def test_allowed_techniques():
    allowed = {"T1078", "T1190", "T1195", "T1552", "T1530", "T1567", "T1486", "T1496"}
    assert set(MITRE_TECHNIQUES) == allowed
    for technique in allowed:
        validate_turn(make_turn("mitre", technique), 2)


@pytest.mark.parametrize("technique", ["T1059", "T1552.001", "t1530", "T1530 "])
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


def test_nearly_equal_effects():
    turn = make_turn("options.0.effects", changes(10, 10, 0, 0))
    turn["options"][1]["effects"] = changes(19, 1, 9, -9)
    assert rejected(turn) == {"distinct_options"}
    turn["options"][1]["effects"] = changes(20, 1, 9, -9)
    validate_turn(turn, 2)
