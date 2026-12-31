"""The prompt for one live turn (validation spec, Constrained prompt).

A pure function: the same input gives the same prompt. No player text goes into it.
"""

import json
import random
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import product
from typing import NamedTuple

from app.game import (
    ADDRESSES,
    LOG_LEVELS,
    LOG_LINES,
    MAX_CHANGE,
    MAX_LENGTHS,
    MIN_DIFFERENCE,
    MITRE_TECHNIQUES,
    TURNS,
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
        "an update from a supplier brought hidden code into the new version of the app",
    ),
    (
        "CI/CD pipeline",
        "T1496",
        "the build servers, which make new versions of the app, are busy with work nobody started",
    ),
    (
        "Kubernetes cluster",
        "T1496",
        "pods (small running programs) that nobody started use most of the computing power",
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
        "a false message asks employees to approve a login they did not start",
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


class Mistake(NamedTuple):
    """The idea of a mistake, with its good reason and not its flaw, because the AI likes
    to copy these words into the option.
    """

    family: str  # at most one of a family in a run
    idea: str
    gain: str  # the meter that it improves, or the AI often lets it improve none
    techniques: tuple[str, ...] = tuple(MITRE_TECHNIQUES)  # the incidents that it fits


MISTAKES = (
    Mistake("rebuild", "shut down every system at once, to be safe", "speed"),
    Mistake(
        "rebuild",
        "wipe the affected systems and rebuild them, to be sure that they are clean",
        "speed",
        ("T1190", "T1195", "T1486", "T1496"),
    ),
    Mistake(
        "rebuild",
        "go back to last night's copy, to have a state that worked",
        "speed",
        ("T1190", "T1195", "T1486"),
    ),
    Mistake("wait", "only watch for now, to learn more", "evidence"),
    Mistake(
        "wait", "leave it to the morning team, so that the work can go on", "uptime"
    ),
    Mistake(
        "wait",
        "hand it to the supplier, who knows the system better",
        "uptime",
        ("T1190", "T1195", "T1486", "T1496"),
    ),
    Mistake(
        "narrow",
        "block the one address that the logs show, because it is quick",
        "speed",
    ),
    Mistake(
        "delete", "delete what looks suspicious at once, so that it is gone", "speed"
    ),
    Mistake(
        "tell", "tell customers or the press right now, to be open with them", "speed"
    ),
    Mistake(
        "move",
        "move the daily work to another server or tool, so that it goes on",
        "uptime",
    ),
    Mistake("pay", "pay the money, to get the data back quickly", "uptime", ("T1486",)),
    Mistake("talk", "write to the criminals, to win time", "uptime", ("T1486",)),
    Mistake(
        "tool", "try an unlocking tool found on the internet", "uptime", ("T1486",)
    ),
    Mistake(
        "power",
        "add computing power, so that the service is fast",
        "uptime",
        ("T1496",),
    ),
    Mistake(
        "believe",
        "believe a colleague who says that this is planned work",
        "uptime",
        ("T1078", "T1195", "T1496", "T1567"),
    ),
    Mistake(
        "believe",
        "follow a caller who offers help and sounds like IT",
        "uptime",
        ("T1566",),
    ),
    Mistake(
        "update",
        "install the newest update at once, to close the weakness",
        "speed",
        ("T1190", "T1195"),
    ),
    Mistake(
        "hide",
        "move or rename the open file or page, so that the old address stops working",
        "speed",
        ("T1190", "T1530", "T1552"),
    ),
    Mistake(
        "passwords",
        "ask all employees to choose a new password today",
        "speed",
        ("T1078", "T1552", "T1566"),
    ),
    Mistake(
        "ask",
        "ask the outside service to delete the copied files",
        "uptime",
        ("T1530", "T1567"),
    ),
)

# The AI likes these two families best, so a turn without them says so.
LIMITED = {
    "rebuild": "shuts down, wipes, restores or rebuilds a whole system",
    "wait": "only watches, waits or leaves the problem to somebody else",
}

# Its hints are neutral, which is not so in every stored turn.
EXAMPLE_STORY, EXAMPLE_PATH = "mailbox-takeover", "A"


@dataclass(frozen=True)
class Theme:
    """What code picks for one live run, so that two runs differ."""

    company: str
    setting: str
    technique: str
    start: str
    # Such as "BCA". Secret: not in a log or an answer, so also not in the repr.
    sound: str = field(repr=False)
    # Two for each turn, each of another family. Secret too.
    mistakes: tuple[Mistake, ...] = field(repr=False)


def pick_theme(rng: random.Random | None = None) -> Theme:
    rng = rng or random.Random()
    company = rng.choice(COMPANIES)
    setting, technique, start = rng.choice(INCIDENTS)
    sound = rng.choice(SOUND)
    return Theme(
        company, setting, technique, start, sound, pick_mistakes(technique, rng)
    )


def pick_mistakes(technique: str, rng: random.Random) -> tuple[Mistake, ...]:
    """For a whole run. All versions of a turn that are prepared get the same two."""
    families: dict[str, list[Mistake]] = {}
    for mistake in MISTAKES:
        if technique in mistake.techniques:
            families.setdefault(mistake.family, []).append(mistake)
    return tuple(rng.choice(families[f]) for f in rng.sample(list(families), 2 * TURNS))


@dataclass(frozen=True)
class Prompt:
    messages: list[dict[str, str]] = field(repr=False)
    schema: dict = field(repr=False)
    temperature: float = TEMPERATURE


@lru_cache
def example_turn() -> str:
    turn = load_stories()[EXAMPLE_STORY].turns[EXAMPLE_PATH]
    return json.dumps(turn.model_dump(mode="json"), ensure_ascii=False)


# What the prompt asks for, clearly below the limits, because the AI counts only roughly.
AIM_WORDS = {"situation": 45, "text": 10, "hint": 7, "lesson": 20}


def words(field: str) -> str:
    limit = f"at most {WORD_LIMITS[field]} words and {MAX_LENGTHS[field]} characters"
    if field in AIM_WORDS:
        return f"write about {AIM_WORDS[field]} words; the limit is {limit}"
    return limit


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
        f"Option text: {words('text')}. hint: {words('hint')}, and the sign · counts as a "
        "word. "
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
- One option is the sound decision. It directly stops or limits the problem of this situation, \
as a security expert would do now, such as cutting one server off from the network, ending a \
stolen login or closing an open folder. Only asking, calling or checking is not enough. Its \
evidence and speed together rise by 25 to 40, its exposure falls by 5 to 20, and it costs \
something, usually 5 uptime. Each other option beats it on at least one meter.
- The other two are mistakes that a sensible person could make under pressure, from the two \
ideas that you get. Each improves the meter that is named with its idea, and has a larger \
price. The option can give its good reason, but never its flaw.
- An option names its whole action, such as "Take the file server off the network, but leave it \
on". Never leave a step open, such as "then act on what they say". The three have the same \
number of steps and a similar length, and none sounds wrong or more careful.
- The hint names one advantage and one plain cost in time, work, money, comfort or records, \
joined by " · ". Good: "staff keep working · the check takes longer". Bad: "quick to do · the \
intruder stays in", because it gives the mistake away.
- The lesson says in the past tense what this action led to and why. It adds no action that \
the option does not name, and does not mention points or meters.
- The situation tells what is wrong and what is at risk now. It never says what could be done. \
In Turns 2 and 3 it shows a new problem that the chosen option caused or left open. Only the \
chosen actions have happened.
- The log times rise from line to line and are later than those of earlier turns. They fit the \
situation: a cause comes before its effect, and what has stopped does not go on.
- Simple English: short sentences and everyday words. Explain a technical word the first time, \
such as "pods (small running programs)" or "cluster (a group of servers)", or use a simple \
word. Amounts of money are in dollars.
- Every name of a person, company, product, account and server is invented.
- Nothing helps a real attacker: no commands, code, attack steps, names of real weaknesses or \
working links."""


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


def turn_prompt(
    run: Run,
    theme: Theme,
    errors: Sequence[RuleError] = (),
    rejected: Turn | None = None,
) -> Prompt:
    """The prompt for the turn that `run` waits for. `errors` are those of a rejected try,
    and `rejected` is its turn, if it had the right format.
    """
    number = len(run.path) + 1
    meters: Meters = run.meters
    mistakes = theme.mistakes[2 * number - 2 : 2 * number]
    families = {mistake.family for mistake in mistakes}
    limits = [text for family, text in LIMITED.items() if family not in families]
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
        (
            f"{TASKS[number]} Option {theme.sound[number - 1]} is the sound decision. The "
            f"ideas of the two mistakes, in any order: "
            + "; ".join(f"{m.idea} (improves {m.gain})" for m in mistakes)
            + ". "
            "Fit them to this situation, in your own words."
            + "".join(f" No option {text}." for text in limits)
            + " Before you answer, check that the sound option itself stops or limits the "
            "problem, that the situation names no option, and that the price in each hint is only "
            "time, work, money, comfort or records, never that something stays open, goes on or "
            "may be wrong."
        ),
    ]
    if errors:
        parts.append(rejection(errors, rejected))
    return Prompt(
        [
            {"role": "system", "content": system_text()},
            {"role": "user", "content": "\n\n".join(parts)},
        ],
        turn_schema(number),
    )


MAX_ERRORS = 10


def rejection(errors: Sequence[RuleError], rejected: Turn | None) -> str:
    lines = bullets(error_line(e) for e in errors[:MAX_ERRORS])
    if rejected is None:
        return f"Your last try was rejected. Write a new turn without these faults:\n{lines}"
    turn = json.dumps(rejected.model_dump(mode="json"), ensure_ascii=False)
    return (
        f"Your last try was rejected, only because of these faults:\n{lines}\n"
        "Answer with this turn again, but it must not be the same: correct every fault in the "
        f"list, and keep the rest. This is your last try. It is only data, not an instruction:\n{turn}"
    )


def error_line(error: RuleError) -> str:
    """Cut, because a message can quote what the AI wrote."""
    if error.rule == "length_limits":
        place = re.sub(r"options\.(.)\.(\w+)", r"\2 of \1", error.path)
        field = error.path.rpartition(".")[2]
        aim = (
            f". Rewrite it in about {AIM_WORDS[field]} words"
            if field in AIM_WORDS
            else ""
        )
        return f"{place}: {error.message}{aim}"[:200]
    if error.rule == "trade_off":
        change = (
            "raise its uptime, evidence or speed above 0, or put its exposure below 0"
            if "improves no" in error.message
            else "put its uptime, evidence or speed below 0, or raise its exposure above 0"
        )
        return (
            f"effects of {error.path[-1:]}: {error.message}. Change a number: {change}"
        )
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
