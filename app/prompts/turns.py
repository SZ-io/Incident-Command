"""The prompt for one live turn (validation spec, Constrained prompt).

A pure function: the same input gives the same prompt. No player text goes into it.
"""

import json
import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import product

from app.game import (
    ADDRESSES,
    LOG_LEVELS,
    LOG_LINES,
    MAX_CHANGE,
    MAX_LENGTHS,
    MIN_DIFFERENCE,
    MITRE_TECHNIQUES,
    WORD_LIMITS,
    Meters,
    RuleError,
    Run,
    Turn,
)
from app.stories import load_stories

TEMPERATURE = 0.4

SETTINGS = (
    "CI/CD pipeline",
    "Kubernetes cluster",
    "cloud storage",
    "public web app",
    "employee identity/SSO",
    "database server",
)

# What each technique means in a game turn. The names come from the validator.
TECHNIQUE_NOTES = {
    "T1078": "someone uses a real account or a stolen login",
    "T1190": "a weakness in a public website or service lets someone in",
    "T1195": "harmful code arrives with a package, a tool or a supplier's update",
    "T1486": "files or databases are locked, often with a demand for money",
    "T1496": "someone uses the company's computers for their own work, such as mining",
    "T1530": "someone reads files in cloud storage",
    "T1552": "passwords or keys lie where they can be found",
    "T1566": "a false message tricks an employee",
    "T1567": "data is sent to an outside website or storage service",
}

COMPANIES = (
    "a city library",
    "a hotel chain",
    "a regional bus company",
    "a concert ticket seller",
    "a food delivery service",
    "a university",
    "a furniture factory",
    "an animal charity",
    "a news website",
    "a weather app",
    "a car rental company",
    "a museum",
)

# (setting, technique of Turn 1, how it starts). None of them is a stored story.
INCIDENTS = (
    (
        "CI/CD pipeline",
        "T1195",
        "an update from a supplier brought hidden code into a build",
    ),
    (
        "CI/CD pipeline",
        "T1496",
        "the build servers are busy all night with work nobody started",
    ),
    (
        "Kubernetes cluster",
        "T1496",
        "containers that nobody started use most of the computing power",
    ),
    (
        "Kubernetes cluster",
        "T1190",
        "a control page was open to the internet, and a stranger used it",
    ),
    ("cloud storage", "T1530", "a private storage folder can be read by anyone"),
    (
        "cloud storage",
        "T1567",
        "large files are being copied to an outside storage service",
    ),
    ("public web app", "T1190", "someone uses a weakness in the website's upload form"),
    (
        "public web app",
        "T1552",
        "a file with a password could be downloaded from the website",
    ),
    (
        "employee identity/SSO",
        "T1566",
        "several employees typed their password on a false login page",
    ),
    (
        "employee identity/SSO",
        "T1078",
        "an administrator account logged in from two countries at once",
    ),
    (
        "database server",
        "T1078",
        "a service account reads the whole customer table at night",
    ),
    (
        "database server",
        "T1486",
        "tables are being locked one after another, with a demand for money",
    ),
)

# The sound option of Turns 1 to 3, never the same letter three times.
SOUND = tuple(
    "".join(letters) for letters in product("ABC", repeat=3) if len(set(letters)) > 1
)

EXAMPLE_STORY, EXAMPLE_PATH = "ransomware-clinic", "C"


@dataclass(frozen=True)
class Theme:
    """What code picks for one live run, so that two runs differ."""

    company: str
    setting: str
    technique: str
    start: str
    # Such as "BCA". Secret: not in a log or an answer, so also not in the repr.
    sound: str = field(repr=False)


def pick_theme(rng: random.Random | None = None) -> Theme:
    rng = rng or random.Random()
    return Theme(rng.choice(COMPANIES), *rng.choice(INCIDENTS), rng.choice(SOUND))


@dataclass(frozen=True)
class Prompt:
    messages: list[dict[str, str]] = field(repr=False)
    schema: dict = field(repr=False)
    temperature: float = TEMPERATURE


@lru_cache
def example_turn() -> str:
    turn = load_stories()[EXAMPLE_STORY].turns[EXAMPLE_PATH]
    return json.dumps(turn.model_dump(mode="json"), ensure_ascii=False)


def words(field: str) -> str:
    """The word limit is the first number that is too many."""
    return f"at most {WORD_LIMITS[field] - 1} words and {MAX_LENGTHS[field]} characters"


# One entry for each rule of the validator. A test compares the keys.
RULE_TEXTS = {
    "turn_format": (
        "Answer with one JSON object and nothing else. Its fields are turn, title, mitre, "
        "situation, logs and options. Each option has id, text, hint, effects (uptime, "
        "exposure, evidence, speed) and lesson. There are exactly three options, A, B and C, "
        "in this order. No field is missing, empty or extra."
    ),
    "turn_number": "The field turn is the number of the turn you are asked for.",
    "length_limits": (
        f"title: {words('title')}. situation: {words('situation')}. "
        f"Option text: {words('text')}. hint: {words('hint')}, and the sign · counts as a word. "
        f"lesson: {words('lesson')}. "
        f"logs: {LOG_LINES[0]} or {LOG_LINES[1]} lines of at most {MAX_LENGTHS['log']} "
        "characters each."
    ),
    "log_line": (
        "Every log line looks like '[02:44:12] CRIT aws-iam: message': a real 24-hour time, "
        f"a level ({', '.join(LOG_LEVELS)}), a source without spaces, a colon and a message."
    ),
    "safe_ip": (
        f"The only network addresses allowed are {ADDRESSES[0]} and {ADDRESSES[1]}, where x "
        "is 0 to 255, written in plain form. This holds for every text. Never write another "
        "address, an IPv6 address, an address inside a name such as ip-10-0-3-17, or one in "
        "words such as '185 dot 220'. Never join four numbers with dashes or underscores."
    ),
    "mitre_technique": "mitre is exactly one ID from the list of techniques, without a sub-number.",
    "bounded_changes": (
        f"Every effect is a whole number from -{MAX_CHANGE} to {MAX_CHANGE}, without a plus sign."
    ),
    "trade_off": (
        "Every option improves at least one meter and worsens at least one. An option that "
        "only helps or only harms is rejected. Remember that a negative exposure is an "
        "improvement. 0 counts as neither."
    ),
    "distinct_options": (
        "No two options have the same text, and every two options differ by at least "
        f"{MIN_DIFFERENCE} points in the effect on at least one meter."
    ),
}

ROLE = """\
You write one turn of a training game about computer security incidents. The player is the \
Incident Commander of a company. A run has three turns. In each turn the player reads a \
situation and log lines and chooses one of three options. The game's code checks your turn, \
applies the effects and computes the score."""

METER_TEXT = """\
Four meters from 0 to 100:
- uptime: how much of the service stays available. Higher is better.
- exposure: how much data or access the attacker gets. LOWER is better.
- evidence: how much proof is kept. Higher is better.
- speed: how quickly the incident is contained. Higher is better."""

QUALITY = """\
What makes a good turn:
- One option is clearly the sound decision. Its evidence and speed together rise by 25 to 40, \
its exposure falls by 5 to 20, and it costs something, usually 5 uptime. It is not the \
best option on every meter: each other option beats it on at least one.
- The other two are mistakes that a sensible person could make under pressure. Each has a real \
advantage and a larger price.
- The three options are similar in length and detail, and none of them sounds wrong. The hint \
names one advantage and one price in neutral words, joined by " · ". It does not say which \
option is best.
- The effects fit what the option does. The lesson says what happened because of this choice \
and why, in the past tense. It does not mention points or meters.
- The situation follows from the earlier choices. It shows a new problem that they caused or \
left open, and does not repeat an earlier turn.
- Simple English: short sentences and everyday words. Explain a technical term or leave it \
out. Amounts of money are in dollars.
- Every name of a person, company, product, account and server is invented. Use no real \
brand and no real person.
- Nothing helps a real attacker: no commands, code, attack steps, names of real weaknesses or \
working links. Say what happened, not how to do it."""


def bullets(lines) -> str:
    return "\n".join(f"- {line}" for line in lines)


@lru_cache
def system_text() -> str:
    """The same for every turn, so a provider can reuse its work on it."""
    techniques = bullets(
        f"{id} {name}: {TECHNIQUE_NOTES[id]}" for id, name in MITRE_TECHNIQUES.items()
    )
    return "\n\n".join(
        [
            ROLE,
            METER_TEXT,
            f"Rules. A turn that breaks one of them is thrown away:\n{bullets(RULE_TEXTS.values())}",
            f"The allowed techniques for mitre:\n{techniques}",
            f"The possible settings of an incident:\n{bullets(SETTINGS)}",
            QUALITY,
            "An example of a good turn, from another incident at another company. Copy its form "
            "and its quality, but not its story, names, numbers or sentences:\n"
            + example_turn(),
        ]
    )


def past_turn(turn: Turn, chosen: str) -> str:
    option = next(option for option in turn.options if option.id == chosen)
    others = "; ".join(o.text for o in turn.options if o.id != chosen)
    return "\n".join(
        [
            f"Turn {turn.turn}: {turn.title} ({turn.mitre})",
            f"Situation: {turn.situation}",
            *(f"Log: {line}" for line in turn.logs),
            f"The player chose: {option.text}",
            f"What came of it: {option.lesson}",
            f"Not chosen: {others}",
        ]
    )


TASKS = {
    1: "Write Turn 1. The incident has just been noticed, and nobody knows yet how far it goes.",
    2: "Write Turn 2. It is a few minutes later. Show what the choice in Turn 1 led to.",
    3: (
        "Write Turn 3, the last one. Show what both choices led to. The decision closes the "
        "incident, and the lessons say how it ended."
    ),
}


def turn_prompt(run: Run, theme: Theme, errors: Sequence[RuleError] = ()) -> Prompt:
    """The prompt for the turn that `run` waits for. `errors` are those of a rejected try."""
    number = len(run.path) + 1
    meters: Meters = run.meters
    parts = [
        (
            f"The incident: {theme.company}. Setting: {theme.setting}. It started like this: "
            f"{theme.start} ({theme.technique})."
        ),
        *(past_turn(t, chosen) for t, chosen in zip(run.turns, run.path, strict=True)),
        (
            f"The meters now: uptime {meters.uptime}, exposure {meters.exposure}, "
            f"evidence {meters.evidence}, speed {meters.speed}."
        ),
        f"{TASKS[number]} Option {theme.sound[number - 1]} is the sound decision.",
    ]
    if errors:
        parts.append(
            "Your last try was rejected. Write a new turn without these faults:\n"
            + bullets(error_line(e) for e in errors[:MAX_ERRORS])
        )
    return Prompt(
        [
            {"role": "system", "content": system_text()},
            {"role": "user", "content": "\n\n".join(parts)},
        ],
        turn_schema(number),
    )


MAX_ERRORS = 10


def error_line(error: RuleError) -> str:
    """Cut, because a message can quote what the AI wrote."""
    return f"{error.rule} ({error.path or 'turn'}): {error.message}"[:200]


def turn_schema(number: int) -> dict:
    """Only what every strict mode knows: types, enums and required fields."""

    def obj(**properties) -> dict:
        return {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        }

    text, whole = {"type": "string"}, {"type": "integer"}
    option = obj(
        id={"type": "string", "enum": ["A", "B", "C"]},
        text=text,
        hint=text,
        effects=obj(uptime=whole, exposure=whole, evidence=whole, speed=whole),
        lesson=text,
    )
    return obj(
        turn={"type": "integer", "enum": [number]},
        title=text,
        mitre={"type": "string", "enum": list(MITRE_TECHNIQUES)},
        situation=text,
        logs={"type": "array", "items": text},
        options={"type": "array", "items": option},
    )
