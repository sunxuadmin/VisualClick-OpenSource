"""Platform-independent authorization and fail-closed execution policy."""
from dataclasses import dataclass
from enum import Enum
import math
import time
from threading import Event
from typing import Protocol


class Halt(RuntimeError):
    """A user-safe reason code. Never put window contents in this exception."""


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int

    def valid(self):
        return all(type(v) is int for v in (self.x, self.y, self.w, self.h)) and self.w > 0 and self.h > 0

    def contains(self, r):
        return self.valid() and r.valid() and self.x <= r.x and self.y <= r.y and r.x+r.w <= self.x+self.w and r.y+r.h <= self.y+self.h

    def overlaps(self, r):
        return self.x < r.x+r.w and r.x < self.x+self.w and self.y < r.y+r.h and r.y < self.y+self.h

    def translated(self, x, y):
        return Rect(self.x+x, self.y+y, self.w, self.h)


@dataclass(frozen=True)
class Window:
    handle: int
    pid: int
    started: int  # process creation time prevents recycled handles/PIDs
    client: Rect  # physical desktop pixels, possibly negative
    dpi: int


@dataclass(frozen=True)
class Match:
    rect: Rect  # physical pixels relative to captured authorized region
    confidence: float
    runner_up: float


class State(Enum):
    PREVIEW = "preview"
    ARMED = "armed"
    STOPPED = "stopped"


class Desktop(Protocol):
    def snapshot(self, handle: int) -> Window: ...
    def validate(self, window: Window, scope: Rect) -> None: ...
    def capture(self, window: Window, scope: Rect): ...
    def prepare_pointer(self, window: Window, scope: Rect, point: tuple, stop: Event): ...
    def click(self, window: Window, scope: Rect, point: tuple, stop: Event): ...


class Session:
    def __init__(self, desktop: Desktop, window: Window, scope: Rect, template, matcher, *, interval=1.0, clock=time.monotonic):
        if not window.client.contains(scope.translated(window.client.x, window.client.y)):
            raise Halt("invalid_scope")
        if not math.isfinite(interval) or not 1 <= interval <= 60:
            raise Halt("invalid_interval")
        self.desktop, self.window, self.scope = desktop, window, scope
        self.template, self.matcher = template.copy(), matcher
        self.interval, self.clock = interval, clock
        self.state, self.stop_event = State.PREVIEW, Event()
        self.last_click = -math.inf

    def stop(self):
        self.stop_event.set()
        self.state = State.STOPPED

    def arm(self):
        if self.stop_event.is_set() or self.state is State.STOPPED:
            raise Halt("reauthorize_required")
        self.desktop.validate(self.window, self.scope)
        self.state = State.ARMED

    def preview(self):
        if self.stop_event.is_set():
            raise Halt("stopped")
        try:
            self.desktop.validate(self.window, self.scope)
            frame = self.desktop.capture(self.window, self.scope)
            self.desktop.validate(self.window, self.scope)
            return frame, self.matcher(frame, self.template)
        except Exception:
            self.stop()
            raise

    def step(self):
        if self.state is not State.ARMED or self.stop_event.is_set():
            raise Halt("not_armed")
        if self.clock() - self.last_click < self.interval:
            raise Halt("rate_limit")
        try:
            frame, match = self.preview()
            # Never execute an old preview: the match above is from this cycle.
            if not Rect(0, 0, self.scope.w, self.scope.h).contains(match.rect):
                raise Halt("invalid_coordinate")
            if self.stop_event.is_set():
                raise Halt("stopped")
            point = (self.scope.x + match.rect.x + match.rect.w//2,
                     self.scope.y + match.rect.y + match.rect.h//2)
            self.desktop.prepare_pointer(self.window, self.scope, point, self.stop_event)
            # Hover can change controls or open a menu. Re-capture/re-match after
            # pointer movement; never click coordinates from the pre-hover image.
            fresh_frame, fresh_match = self.preview()
            if fresh_match.rect != match.rect:
                raise Halt("target_moved")
            frame, match = fresh_frame, fresh_match
            self.desktop.validate(self.window, self.scope)
            self.desktop.click(self.window, self.scope, point, self.stop_event)
            self.last_click = self.clock()
            return frame, match
        except Exception:
            self.stop()
            raise
