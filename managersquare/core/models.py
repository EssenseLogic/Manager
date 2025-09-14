
from dataclasses import dataclass
from typing import Optional

@dataclass
class TeamMember:
    id: Optional[int]
    name: str
    role: str = ""
    hourly_rate: float = 0.0
