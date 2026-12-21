"""Short-term cursor prediction and online comparison with a stationary cursor."""

from collections import deque

import numpy as np


class PointerForecast:
    """Predict 120 ms ahead, keeping the scores across tracking interruptions.

    Pass None on tracking loss or a mode change. Create a fresh instance for
    a new measurement session. All times are monotonic seconds.
    """

    HORIZON = 0.120
    MAX_GAP = 0.300
    HISTORY = 0.150

    def __init__(self, width=960, height=620):
        self._bounds = np.array([width - 1, height - 1])
        self._history = deque()
        self._pending = deque()
        self.count = 0
        self._error = 0.0
        self._baseline_error = 0.0

    @property
    def mae(self):
        return self._error / self.count if self.count else None

    @property
    def baseline_mae(self):
        return self._baseline_error / self.count if self.count else None

    def _reset_tracking(self):
        self._history.clear()
        self._pending.clear()

    def update(self, point, now):
        """Return a predicted pixel position, or None until two points are available."""
        if point is None or not np.isfinite(now) or not np.all(np.isfinite(point)):
            self._reset_tracking()
            return None
        current = np.array(point, dtype=float)
        if self._history:
            last_time, last = self._history[-1]
            if not 0 < now - last_time <= self.MAX_GAP:
                self._reset_tracking()
            else:
                # Only score forecasts once both frames bracketing their due time exist.
                while self._pending and self._pending[0][0] <= now:
                    due, prediction, baseline = self._pending.popleft()
                    fraction = (due - last_time) / (now - last_time)
                    actual = last + fraction * (current - last)
                    self._error += np.linalg.norm(prediction - actual)
                    self._baseline_error += np.linalg.norm(baseline - actual)
                    self.count += 1

        self._history.append((now, current))
        if len(self._history) < 2:
            return None
        # Keep the two latest frames even at low frame rates.
        while len(self._history) > 2 and now - self._history[0][0] > self.HISTORY:
            self._history.popleft()
        times, points = zip(*self._history)
        relative = np.asarray(times) - now
        centered = relative - relative.mean()
        # Least-squares velocity in pixels per second, anchored at the current point.
        velocity = centered @ (np.asarray(points) - current) / (centered @ centered)
        prediction = np.clip(current + velocity * self.HORIZON, 0, self._bounds)
        self._pending.append((now + self.HORIZON, prediction.copy(), current))
        return prediction
