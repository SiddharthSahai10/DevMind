from typing import Literal
from pydantic import BaseModel, Field


class PerceptionSchema(BaseModel):
    error_type: str = Field(description="The exception/error class, e.g. TimeoutError, KeyError")
    library: str = Field(description="The library or framework the error originates from, e.g. sqlalchemy, requests")


class SupervisorSchema(BaseModel):
    plan: Literal["research", "execution", "both", "neither"] = Field(
        description="research: look up Stack Overflow + PyPI. execution: run code to verify a fix. "
        "both: do both. neither: only when memory already holds the fix or the fix is not a code change."
    )
    reason: str = Field(description="One sentence justifying the plan")


class FixSchema(BaseModel):
    fix_code: str = Field(
        description="A short, self-contained Python script that applies the fix to a minimal reproduction of the "
        "error and ends with assert statements. Exit code 0 must mean the fix works."
    )
