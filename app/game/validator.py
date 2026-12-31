"""The validator for live turns and offline stories (validation spec)."""

import json
import re
from collections.abc import Iterator
from ipaddress import IPv6Address
from itertools import combinations, dropwhile, groupby
from typing import NamedTuple
from unicodedata import normalize

from pydantic import ValidationError

from .turn import Turn, visible

MITRE_TECHNIQUES = {
    "T1078": "Valid Accounts",
    "T1190": "Exploit Public-Facing Application",
    "T1195": "Supply Chain Compromise",
    "T1486": "Data Encrypted for Impact",
    "T1496": "Resource Hijacking",
    "T1530": "Data from Cloud Storage",
    "T1552": "Unsecured Credentials",
    "T1566": "Phishing",
    "T1567": "Exfiltration Over Web Service",
}

MAX_CHANGE = 25
MIN_DIFFERENCE = 10
LOG_LINES = (3, 4)  # how many a turn may have
LOG_LEVELS = ("INFO", "WARN", "ALERT", "CRIT")
ADDRESSES = ("203.0.113.x", "198.51.100.x")  # reserved for examples
# Words: every text may have at most this many. The AI cannot count words exactly, so
# these leave room, and the characters below protect the screen.
WORD_LIMITS = {"title": 7, "situation": 59, "text": 18, "hint": 12, "lesson": 40}
# Characters: every text may have at most this many.
MAX_LENGTHS = {
    "title": 60,
    "situation": 400,
    "text": 110,
    "hint": 70,
    "lesson": 220,
    "log": 140,
}

FENCE = re.compile(r"```(?:json)?[ \t]*\r?\n(.*)\n[ \t]*```", re.DOTALL)
LOG_LINE = re.compile(
    r"\[(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]\] "
    rf"(?:{'|'.join(LOG_LEVELS)}) [^\s:]+: \S.*"
)
LOG_LINE_HELP = (
    "must look like '[02:44:12] CRIT aws-iam: message', with level "
    f"{', '.join(LOG_LEVELS[:-1])} or {LOG_LEVELS[-1]} and no spaces in the source"
)

# Four numbers joined by dots, also when a dot is disguised as [.] or (dot).
DOT = r"(?:\.|\[\.\]|\(\.\)|\[dot\]|\(dot\))"
DOTTED_ADDRESS = re.compile(
    rf"(?<![0-9])(?<![0-9]\.)[0-9]+(?:{DOT}[0-9]+){{3}}(?!{DOT}?[0-9])", re.IGNORECASE
)
ALLOWED_ADDRESS = re.compile(
    rf"(?:{'|'.join(re.escape(a.removesuffix('.x')) for a in ADDRESSES)})"
    r"\.(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])"
)
# A name such as ip-10-0-3-17, and one of its parts that can belong to an address.
JOINED_NAME = re.compile(r"[0-9A-Za-z]+(?:[-_]+[0-9A-Za-z]+)+")
ADDRESS_PART = re.compile(r"0|[1-9][0-9]{0,2}")
ADDRESS_IN_WORDS = re.compile(
    r"(?<![0-9])[0-9]{1,3}(?:\s+dot\s+[0-9]{1,3})+(?![0-9])", re.IGNORECASE
)

HEX_GROUP = re.compile(r"[0-9A-Fa-f]{0,4}")

Faults = Iterator[tuple[str, str]]  # (path, message)


class RuleError(NamedTuple):
    rule: str
    path: str  # such as "options.B"; empty for the whole turn
    message: str


class TurnRejected(Exception):
    """The turn breaks at least one rule. Messages may quote AI text. `turn` is the
    rejected turn, or None if its format is wrong.
    """

    def __init__(self, errors: list[RuleError], turn: Turn | None = None):
        super().__init__(
            "; ".join(f"{e.rule} ({e.path or 'turn'}): {e.message}" for e in errors)
        )
        self.errors = errors
        self.turn = turn


def parse_turn(text: str, expected_turn: int) -> Turn:
    """Validate a turn written as JSON text, which may be inside one code fence."""
    text = text.strip()
    if fenced := FENCE.fullmatch(text):
        text = fenced[1]
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise TurnRejected(
            [RuleError("turn_format", "", f"invalid JSON: {error}")]
        ) from error
    return validate_turn(data, expected_turn)


def validate_turn(data: object, expected_turn: int) -> Turn:
    """Return the turn unchanged, or raise TurnRejected with every broken rule."""
    try:
        turn = Turn.model_validate(data)
    except ValidationError as error:
        raise TurnRejected(
            [
                RuleError("turn_format", ".".join(map(str, e["loc"])), e["msg"])
                for e in error.errors()
            ]
        ) from error

    errors = [
        RuleError(rule, *fault)
        for rule, check in RULES.items()
        for fault in check(turn)
    ]
    if turn.turn not in (1, 2, 3) or turn.turn != expected_turn:
        errors.append(RuleError("turn_number", "turn", f"must be {expected_turn}"))
    if errors:
        raise TurnRejected(errors, turn)
    return turn


def texts(turn: Turn) -> Iterator[tuple[str, str, str]]:
    """Every text except the log lines, as (path, field, text)."""
    yield "title", "title", turn.title
    yield "situation", "situation", turn.situation
    for option in turn.options:
        for field in ("text", "hint", "lesson"):
            yield f"options.{option.id}.{field}", field, getattr(option, field)


def length_limits(turn: Turn) -> Faults:
    for path, field, text in texts(turn):
        count = len(text.split())
        if count > WORD_LIMITS[field]:
            yield path, f"{count} words, at most {WORD_LIMITS[field]}"
        if len(text) > MAX_LENGTHS[field]:
            yield path, f"{len(text)} characters, at most {MAX_LENGTHS[field]}"
    if len(turn.logs) not in LOG_LINES:
        yield "logs", f"must have {LOG_LINES[0]} or {LOG_LINES[1]} log lines"
    for i, line in enumerate(turn.logs):
        if len(line) > MAX_LENGTHS["log"]:
            yield f"logs.{i}", f"{len(line)} characters, at most {MAX_LENGTHS['log']}"


def log_line(turn: Turn) -> Faults:
    for i, line in enumerate(turn.logs):
        if not (LOG_LINE.fullmatch(line) and LOG_LINE.fullmatch(visible(line))):
            yield f"logs.{i}", LOG_LINE_HELP


def safe_ip(turn: Turn) -> Faults:
    logs = [(f"logs.{i}", line) for i, line in enumerate(turn.logs)]
    for path, text in [(path, text) for path, _, text in texts(turn)] + logs:
        for address in unsafe_addresses(text):
            yield path, f"{address} is not allowed; use {' or '.join(ADDRESSES)}"


def plain(text: str) -> str:
    """The text as a reader sees it: no invisible characters, and ASCII digits and dots."""
    text = normalize("NFKC", visible(text)).replace("\u3002", ".")
    return re.sub(r"\d", lambda digit: str(int(digit[0])), text)


def unsafe_addresses(written: str) -> Iterator[str]:
    text = plain(written)
    for address in DOTTED_ADDRESS.findall(text):
        # An allowed address must also be written in plain form.
        if not ALLOWED_ADDRESS.fullmatch(address) or address not in written:
            yield address
    yield from joined_addresses(text)
    yield from ADDRESS_IN_WORDS.findall(text)
    # Whole runs only, so that times and ARNs do not match.
    for run in re.findall(r"[0-9A-Za-z:.]+", text):
        # An address may be followed by a full stop or colon, but may also end in "::".
        for address in (run, without_label(run)):
            if is_ipv6(address.strip(".")) or is_ipv6(address.rstrip(".:")):
                yield address
                break


def joined_addresses(text: str) -> Iterator[str]:
    """Names with exactly four numbers in a row. A longer row, a year or "02" is a date."""
    for name in JOINED_NAME.findall(text):
        parts = re.split("[-_]+", name)
        for is_number, row in groupby(parts, lambda p: bool(ADDRESS_PART.fullmatch(p))):
            if is_number and len(list(row)) == 4:
                yield name
                break


def without_label(run: str) -> str:
    """The rest of "src:2001:db8::1" after "src:". Empty for a name like "s3:::db01"."""
    groups = list(dropwhile(lambda g: not HEX_GROUP.fullmatch(g), run.split(":")))
    return ":".join(groups) if groups and groups[0] else ""


def is_ipv6(text: str) -> bool:
    if not re.search("[0-9]", text):  # "::" alone is not meant as an address
        return False
    try:
        IPv6Address(text)
    except ValueError:
        return False
    return True


def mitre_technique(turn: Turn) -> Faults:
    if turn.mitre not in MITRE_TECHNIQUES:
        yield "mitre", f"must be exactly one of {', '.join(MITRE_TECHNIQUES)}"


def bounded_changes(turn: Turn) -> Faults:
    for option in turn.options:
        for meter, change in option.effects:
            if abs(change) > MAX_CHANGE:
                yield (
                    f"options.{option.id}.effects.{meter}",
                    f"must be from -{MAX_CHANGE} to +{MAX_CHANGE}",
                )


def trade_off(turn: Turn) -> Faults:
    for option in turn.options:
        effects = option.effects
        # Lower exposure is better.
        gains = (effects.uptime, -effects.exposure, effects.evidence, effects.speed)
        if max(gains) <= 0:
            yield (
                f"options.{option.id}",
                "improves no meter; it must improve at least one",
            )
        if min(gains) >= 0:
            yield (
                f"options.{option.id}",
                "worsens no meter; it must worsen at least one",
            )


def words(text: str) -> list[str]:
    return plain(text).casefold().split()


def distinct_options(turn: Turn) -> Faults:
    for first, second in combinations(turn.options, 2):
        path = f"options.{second.id}"
        if words(first.text) == words(second.text):
            yield path, f"has the same text as option {first.id}"
        pairs = zip(first.effects, second.effects, strict=True)
        if all(abs(a - b) < MIN_DIFFERENCE for (_, a), (_, b) in pairs):
            yield (
                path,
                f"must differ from option {first.id} by at least {MIN_DIFFERENCE} on one meter",
            )


RULES = {
    "length_limits": length_limits,
    "log_line": log_line,
    "safe_ip": safe_ip,
    "mitre_technique": mitre_technique,
    "bounded_changes": bounded_changes,
    "trade_off": trade_off,
    "distinct_options": distinct_options,
}
