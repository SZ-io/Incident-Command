"""The turn format. It checks structure only; the game rules are in validator.py."""

from typing import Annotated
from unicodedata import category

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator


def visible(text: str) -> str:
    """The text without control and format characters, which nobody can see."""
    return "".join(c for c in text if c.isspace() or category(c) not in ("Cc", "Cf"))


def not_blank(text: str) -> str:
    # JSON can hold half of a surrogate pair, but it cannot be sent to a browser.
    if any(category(c) == "Cs" for c in text):
        raise ValueError("must not contain half of a surrogate pair")
    if not visible(text).strip():
        raise ValueError("must not be blank")
    return text


Text = Annotated[str, AfterValidator(not_blank)]


class TurnPart(BaseModel):
    # strict: "10" or 10.5 is rejected as a meter change, never converted.
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid")


class Effects(TurnPart):
    uptime: int
    exposure: int
    evidence: int
    speed: int


class Option(TurnPart):
    id: str
    text: Text
    hint: Text
    effects: Effects
    lesson: Text


class Turn(TurnPart):
    turn: int
    title: Text
    mitre: Text
    situation: Text
    # Tuples cannot be changed later. Not strict, because JSON gives lists.
    logs: Annotated[tuple[Text, ...], Field(strict=False)]
    options: Annotated[tuple[Option, ...], Field(strict=False)]

    @field_validator("options")
    @classmethod
    def three_options_in_order(cls, options: tuple[Option, ...]) -> tuple[Option, ...]:
        if [option.id for option in options] != ["A", "B", "C"]:
            raise ValueError("must be exactly three options: A, B and C, in that order")
        return options
