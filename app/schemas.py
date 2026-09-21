from pydantic import BaseModel, Field


class PerceptionSchema(BaseModel):
    error_type: str = Field(description="The exception/error class, e.g. TimeoutError, KeyError")
    library: str = Field(description="The library or framework the error originates from, e.g. sqlalchemy, requests")
    needs_research: bool = Field(
        description="True if this looks like a library-specific issue worth checking Stack Overflow for, "
        "False if it's an obvious/simple fix that doesn't need external lookup"
    )
