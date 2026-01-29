
from pydantic import BaseModel, Field  # <-- NEW/CORRECT

class SessionSummary(BaseModel):
    """Schema for summarizing a support session."""
    topic: str = Field(description="A 3-5 word title for the technical issue.")
    summary: str = Field(description="A concise 2-sentence summary of the issue and resolution.")
    status: str = Field(description="The final status: 'RESOLVED' or 'UNRESOLVED'.")