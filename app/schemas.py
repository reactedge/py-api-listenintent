from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Level = Literal["beginner", "intermediate", "advanced"]
ShortText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)
]


class Exercise(BaseModel):
    model_config = ConfigDict(extra="forbid")
    level: Level
    story: str = Field(max_length=1200)
    answer: ShortText

    @field_validator("story")
    @classmethod
    def validate_lines(cls, story: str) -> str:
        lines = story.replace("\r\n", "\n").split("\n")
        if not 3 <= len(lines) <= 5 or any(not line.strip() for line in lines):
            raise ValueError("Le récit doit contenir 3 à 5 lignes non vides.")
        return "\n".join(lines)


class Evaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    painPoints: list[ShortText] = Field(min_length=1, max_length=3)
    feedback: ShortText
    accepted: bool
