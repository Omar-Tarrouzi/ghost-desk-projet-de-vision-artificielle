"""Shared contracts for keyboard, tracking and mouse modules."""
from dataclasses import dataclass
from enum import Enum
from math import isfinite


@dataclass(frozen=True)
class Point3D:
    x: float
    y: float
    z: float

    def __post_init__(self) -> None:
        if not all(isfinite(v) for v in (self.x, self.y, self.z)):
            raise ValueError("Point coordinates must be finite")


@dataclass(frozen=True)
class HandObservation:
    landmarks: tuple[Point3D, ...]
    timestamp_s: float
    image_width: int
    image_height: int
    handedness: str | None = None
    confidence: float | None = None

    def __post_init__(self) -> None:
        if len(self.landmarks) != 21:
            raise ValueError("A hand must contain exactly 21 landmarks")
        if not all(isinstance(point, Point3D) for point in self.landmarks):
            raise ValueError("Landmarks must be Point3D values")
        if not isfinite(self.timestamp_s) or self.timestamp_s < 0:
            raise ValueError("Timestamp must be finite and nonnegative")
        if self.image_width <= 0 or self.image_height <= 0:
            raise ValueError("Image dimensions must be positive")
        if self.handedness not in (None, "Left", "Right"):
            raise ValueError("Unknown handedness")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("Confidence must be in [0, 1]")


class EventType(str, Enum):
    KEY_PRESS = "KEY_PRESS"
    MOUSE_MOVE = "MOUSE_MOVE"
    MOUSE_DOWN = "MOUSE_DOWN"
    MOUSE_UP = "MOUSE_UP"
    MOUSE_CLICK = "MOUSE_CLICK"
    SCROLL = "SCROLL"
    MODE_SWITCH = "MODE_SWITCH"


@dataclass(frozen=True)
class InteractionEvent:
    kind: EventType
    timestamp_s: float
    payload: dict[str, object]
    confidence: float | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.kind, EventType):
            raise ValueError("Use an EventType value")
        if not isfinite(self.timestamp_s) or self.timestamp_s < 0:
            raise ValueError("Timestamp must be finite and nonnegative")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("Confidence must be in [0, 1]")
