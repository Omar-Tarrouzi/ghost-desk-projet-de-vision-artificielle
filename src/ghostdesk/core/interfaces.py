"""Structural interface implemented by each interaction detector."""
from typing import Protocol
from ghostdesk.core.events import HandObservation, InteractionEvent


class Detector(Protocol):
    def process(self, hands: list[HandObservation]) -> list[InteractionEvent]:
        """Convert observations to events without system side effects."""
        ...

    def reset(self) -> None:
        """Clear temporal state after tracking loss or a mode change."""
        ...
