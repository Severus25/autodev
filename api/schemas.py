from typing import Optional

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    task: str = Field(min_length=5, max_length=2000)
    max_iters: Optional[int] = Field(default=None, ge=1, le=10)


class RunCreated(BaseModel):
    id: str