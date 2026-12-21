from typing import Literal

from pydantic import BaseModel

State = Literal["up", "down"]


class Readiness(BaseModel):
    database: State
    redis: State
