from typing import Literal
from pydantic import BaseModel, Field


class PerceptionSchema(BaseModel):
    error_type: str = Field(description="The exception/error class, e.g. TimeoutError, KeyError")
    library: str = Field(description="The library or framework the error originates from, e.g. sqlalchemy, requests")


class SupervisorSchema(BaseModel):
    plan: Literal["research", "execution", "both", "neither"] = Field(
        description="research: look up Stack Overflow + PyPI. execution: run code to verify a fix. "
        "both: do both. neither: memory or general knowledge is already enough."
    )
    reason: str = Field(description="One sentence justifying the plan")
