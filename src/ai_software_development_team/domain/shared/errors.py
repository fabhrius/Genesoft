
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType
from typing import Mapping


class PlatformErrorCategory(str, Enum):
    INVALID_REQUEST = "INVALID_REQUEST"
    BUSINESS_REJECTION = "BUSINESS_REJECTION"
    AUTHORIZATION = "AUTHORIZATION"
    DEPENDENCY = "DEPENDENCY"
    PERSISTENCE = "PERSISTENCE"
    CONCURRENCY = "CONCURRENCY"
    UNCERTAIN_OUTCOME = "UNCERTAIN_OUTCOME"
    INTERNAL = "INTERNAL"


@dataclass(frozen=True)
class PlatformError:
    code: str
    category: PlatformErrorCategory
    message: str
    details: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.code, str) or not self.code.strip():
            raise ValueError("Error code must be a non-empty string.")

        if not isinstance(self.category, PlatformErrorCategory):
            raise TypeError("Category must be a PlatformErrorCategory.")

        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Error message must be a non-empty string.")

        if self.details is not None:
            if not isinstance(self.details, Mapping):
                raise TypeError("Details must be a mapping or None.")

            object.__setattr__(
                self,
                "details",
                MappingProxyType(dict(self.details)),
            )
