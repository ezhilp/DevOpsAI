from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TokenContext:
    sub: str
    email: str
    agent_id: str
    groups: list[str] = field(default_factory=list)
    name: str | None = None
    role: str | None = None


@dataclass
class AuthorizationDecision:
    allowed: bool
    reason: str | None = None
