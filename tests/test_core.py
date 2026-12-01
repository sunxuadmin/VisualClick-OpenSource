from threading import Event
import numpy as np
import pytest
from visualclick.core import Halt, Rect, Window, Session, State
from visualclick.matching import match_template


class FakeDesktop:
    def __init__(self, dpi=96, origin=(-1920, 0)):
        self.window = Window(123, 10, 55, Rect(*origin, 300, 200), dpi)
        self.valid = True
        self.clicks = []
        self.frame = np.zeros((200, 300, 3), dtype=np.uint8)
        self.template = np.random.default_rng(1).integers(0, 256, (20, 30, 3), dtype=np.uint8)
        self.frame[50:70, 60:90] = self.template
    def validate(self, window, scope):
        if not self.valid or window != self.window:
            raise Halt("window_changed")
    def capture(self, window, scope):
        return self.frame.copy()
    def prepare_pointer(self, window, scope, point, stop):
        self.validate(window, scope)
    def click(self, window, scope, point, stop):
        self.validate(window, scope)
        if stop.is_set():
            raise Halt("stopped")
        self.clicks.append(point)


def session(d=None, **kwargs):
    d = d or FakeDesktop()
    return Session(d, d.window, Rect(0, 0, 300, 200), d.template, match_template, **kwargs)


@pytest.mark.parametrize("dpi", [96, 120, 144])
@pytest.mark.parametrize("origin", [(-1920, 0), (0, 0), (1920, -400)])
def test_preview_and_click_physical_coordinates(dpi, origin):
    d = FakeDesktop(dpi, origin)
    s = session(d)
    _, result = s.preview()
    assert result.confidence > .99 and d.clicks == []
    s.arm()
    s.step()
    assert d.clicks == [(75, 60)]
    with pytest.raises(Halt, match="rate_limit"):
        s.step()


def test_focus_loss_and_restart_require_new_authorization():
    d = FakeDesktop()
    s = session(d)
    s.arm()
    d.valid = False
    with pytest.raises(Halt):
        s.step()
    assert s.state == State.STOPPED and not d.clicks
    with pytest.raises(Halt):
        s.arm()
    assert session().state == State.PREVIEW


@pytest.mark.parametrize("change", ["dpi", "origin", "pid", "started"])
def test_window_changes_stop(change):
    d = FakeDesktop()
    s = session(d)
    s.arm()
    from dataclasses import replace
    edits = dict(dpi=120) if change == "dpi" else dict(client=Rect(0,0,300,200)) if change == "origin" else {change:999}
    d.window = replace(d.window, **edits)
    with pytest.raises(Halt):
        s.step()
    assert not d.clicks


def test_stop_between_match_and_click():
    d = FakeDesktop()
    s = session(d)
    def matching(frame, template):
        s.stop()
        return match_template(frame, template)
    s.matcher = matching
    s.arm()
    with pytest.raises(Halt):
        s.step()
    assert not d.clicks


def test_reject_ambiguous_low_flat_and_bounds():
    d = FakeDesktop()
    d.frame[100:120, 100:130] = d.template
    with pytest.raises(Halt, match="ambiguous"):
        match_template(d.frame, d.template)
    with pytest.raises(Halt, match="low_confidence"):
        match_template(np.zeros_like(d.frame), d.template)
    with pytest.raises(Halt, match="featureless"):
        match_template(d.frame, np.zeros_like(d.template))
    with pytest.raises(Halt, match="invalid_scope"):
        Session(d, d.window, Rect(-1,0,300,200), d.template, match_template)


def test_occlusion_after_capture_stops():
    d = FakeDesktop()
    s = session(d)
    old = d.capture
    def capture(*args):
        d.valid = False
        return old(*args)
    d.capture = capture
    s.arm()
    with pytest.raises(Halt):
        s.step()
    assert not d.clicks


def test_hover_target_change_is_rematched_and_stops():
    d = FakeDesktop()
    s = session(d)
    s.arm()
    def hover(*args):
        d.frame[:] = 0
        d.frame[90:110,110:140] = d.template
    d.prepare_pointer = hover
    with pytest.raises(Halt, match="target_moved"):
        s.step()
    assert not d.clicks
