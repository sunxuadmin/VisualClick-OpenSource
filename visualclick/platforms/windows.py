"""Windows 10/11 x64 physical-pixel adapter. No background input APIs."""
import ctypes as C
from ctypes import wintypes as W
import os
import threading
import time
import numpy as np
from PIL import ImageGrab
from ..core import Halt, Rect, Window

U = C.WinDLL("user32", use_last_error=True)
K = C.WinDLL("kernel32", use_last_error=True)
D = C.WinDLL("dwmapi", use_last_error=True)
PTR = C.c_size_t
WNDPROC = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
EVENTPROC = C.WINFUNCTYPE(None, W.HANDLE, W.DWORD, W.HWND, W.LONG, W.LONG, W.DWORD, W.DWORD)


def api(dll, name, result, *args):
    f = getattr(dll, name)
    f.restype, f.argtypes = result, list(args)
    return f


api(U, "GetForegroundWindow", W.HWND)
api(U, "GetAncestor", W.HWND, W.HWND, W.UINT)
api(U, "GetWindow", W.HWND, W.HWND, W.UINT)
api(U, "IsWindow", W.BOOL, W.HWND)
api(U, "IsWindowVisible", W.BOOL, W.HWND)
api(U, "IsIconic", W.BOOL, W.HWND)
api(U, "GetWindowRect", W.BOOL, W.HWND, C.POINTER(W.RECT))
api(U, "GetClientRect", W.BOOL, W.HWND, C.POINTER(W.RECT))
api(U, "ClientToScreen", W.BOOL, W.HWND, C.POINTER(W.POINT))
api(U, "GetWindowThreadProcessId", W.DWORD, W.HWND, C.POINTER(W.DWORD))
api(U, "GetWindowTextLengthW", C.c_int, W.HWND)
api(U, "GetWindowTextW", C.c_int, W.HWND, W.LPWSTR, C.c_int)
api(U, "EnumWindows", W.BOOL, WNDPROC, W.LPARAM)
api(U, "GetDpiForWindow", W.UINT, W.HWND)
api(U, "SetProcessDpiAwarenessContext", W.BOOL, W.HANDLE)
api(U, "GetThreadDpiAwarenessContext", W.HANDLE)
api(U, "AreDpiAwarenessContextsEqual", W.BOOL, W.HANDLE, W.HANDLE)
api(U, "WindowFromPoint", W.HWND, W.POINT)
api(U, "GetPhysicalCursorPos", W.BOOL, C.POINTER(W.POINT))
api(U, "SetPhysicalCursorPos", W.BOOL, C.c_int, C.c_int)
api(U, "GetAsyncKeyState", C.c_short, C.c_int)
api(U, "GetSystemMetrics", C.c_int, C.c_int)
api(U, "RegisterHotKey", W.BOOL, W.HWND, C.c_int, W.UINT, W.UINT)
api(U, "UnregisterHotKey", W.BOOL, W.HWND, C.c_int)
api(U, "SetWinEventHook", W.HANDLE, W.DWORD, W.DWORD, W.HMODULE, EVENTPROC, W.DWORD, W.DWORD, W.DWORD)
api(U, "UnhookWinEvent", W.BOOL, W.HANDLE)
api(U, "PeekMessageW", W.BOOL, C.POINTER(W.MSG), W.HWND, W.UINT, W.UINT, W.UINT)
api(U, "TranslateMessage", W.BOOL, C.POINTER(W.MSG))
api(U, "DispatchMessageW", C.c_ssize_t, C.POINTER(W.MSG))
api(K, "OpenProcess", W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
api(K, "CloseHandle", W.BOOL, W.HANDLE)
api(K, "GetProcessTimes", W.BOOL, W.HANDLE, *([C.POINTER(W.FILETIME)]*4))
api(D, "DwmGetWindowAttribute", C.c_long, W.HWND, W.DWORD, C.c_void_p, W.DWORD)


class MonitorInfo(C.Structure):
    _fields_ = [("cbSize", W.DWORD), ("rcMonitor", W.RECT), ("rcWork", W.RECT), ("dwFlags", W.DWORD)]


api(U, "MonitorFromRect", W.HANDLE, C.POINTER(W.RECT), W.DWORD)
api(U, "GetMonitorInfoW", W.BOOL, W.HANDLE, C.POINTER(MonitorInfo))


class Mouse(C.Structure):
    _fields_ = [("dx", W.LONG), ("dy", W.LONG), ("mouseData", W.DWORD),
                ("dwFlags", W.DWORD), ("time", W.DWORD), ("dwExtraInfo", PTR)]


class Keyboard(C.Structure):
    _fields_ = [("wVk", W.WORD), ("wScan", W.WORD), ("dwFlags", W.DWORD), ("time", W.DWORD), ("dwExtraInfo", PTR)]


class Hardware(C.Structure):
    _fields_ = [("uMsg", W.DWORD), ("wParamL", W.WORD), ("wParamH", W.WORD)]


class Payload(C.Union):
    _fields_ = [("mi", Mouse), ("ki", Keyboard), ("hi", Hardware)]


class Input(C.Structure):
    _anonymous_ = ("data",)
    _fields_ = [("type", W.DWORD), ("data", Payload)]


api(U, "SendInput", W.UINT, W.UINT, C.POINTER(Input), C.c_int)


def enable_dpi():
    if C.sizeof(C.c_void_p) != 8:
        raise Halt("requires_windows_x64")
    U.SetProcessDpiAwarenessContext(C.c_void_p(-4))  # PER_MONITOR_AWARE_V2
    if not U.AreDpiAwarenessContextsEqual(U.GetThreadDpiAwarenessContext(), C.c_void_p(-4)):
        raise Halt("dpi_awareness_failed")


def uncloaked(hwnd):
    value = W.DWORD()
    return D.DwmGetWindowAttribute(hwnd, 14, C.byref(value), C.sizeof(value)) == 0 and not value.value


class WindowsDesktop:
    def __init__(self):
        enable_dpi()
        self.guard = None
        self.closed = threading.Event()
        self.ready = threading.Event()
        self.hotkey_ok = False
        self.emergency = threading.Event()
        self.thread = threading.Thread(target=self._watch, daemon=True)
        self.thread.start()
        if not self.ready.wait(3) or not self.hotkey_ok:
            self.close()
            raise Halt("emergency_hotkey_unavailable")

    def _watch(self):
        @EVENTPROC
        def changed(hook, event, hwnd, obj, child, tid, stamp):
            guard = self.guard
            if guard and hwnd != guard[0].handle:
                guard[2].set()
        hook = U.SetWinEventHook(3, 3, None, changed, 0, 0, 0)
        self.hotkey_ok = bool(hook and U.RegisterHotKey(None, 81, 0x4000, 0x77))  # F8 / MOD_NOREPEAT
        self.ready.set()
        msg = W.MSG()
        try:
            while not self.closed.wait(.01):
                while U.PeekMessageW(C.byref(msg), None, 0, 0, 1):
                    if msg.message == 0x312 and msg.wParam == 81:
                        self.emergency.set()
                        if self.guard:
                            self.guard[2].set()
                    U.TranslateMessage(C.byref(msg))
                    U.DispatchMessageW(C.byref(msg))
                guard = self.guard
                if guard and not guard[2].is_set():
                    try:
                        self.validate(guard[0], guard[1])
                    except Exception:
                        guard[2].set()
        finally:
            self.hotkey_ok = False
            if self.guard:
                self.guard[2].set()
            if hook:
                U.UnhookWinEvent(hook)
            U.UnregisterHotKey(None, 81)

    def begin_guard(self, window, scope, stop):
        self.guard = (window, scope, stop)
        self.validate(window, scope)

    def end_guard(self):
        self.guard = None

    def close(self):
        self.closed.set()
        if self.guard:
            self.guard[2].set()
        if self.thread is not threading.current_thread():
            self.thread.join(timeout=2)

    def snapshot(self, hwnd):
        if not U.IsWindow(hwnd) or not U.IsWindowVisible(hwnd) or U.IsIconic(hwnd) or not uncloaked(hwnd):
            raise Halt("window_unavailable")
        pid = W.DWORD()
        U.GetWindowThreadProcessId(hwnd, C.byref(pid))
        process = K.OpenProcess(0x1000, False, pid.value)
        if not process:
            raise Halt("window_inaccessible")
        try:
            times = [W.FILETIME() for _ in range(4)]
            if not K.GetProcessTimes(process, *(C.byref(t) for t in times)):
                raise Halt("window_inaccessible")
            started = (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        finally:
            K.CloseHandle(process)
        r, p = W.RECT(), W.POINT(0, 0)
        if not U.GetClientRect(hwnd, C.byref(r)) or not U.ClientToScreen(hwnd, C.byref(p)):
            raise Halt("invalid_coordinate")
        return Window(int(hwnd), pid.value, started, Rect(p.x, p.y, r.right, r.bottom), U.GetDpiForWindow(hwnd))

    def windows(self):
        found = []
        @WNDPROC
        def visit(hwnd, param):
            try:
                w = self.snapshot(hwnd)
                if w.pid != os.getpid() and w.client.valid():
                    n = U.GetWindowTextLengthW(hwnd)
                    title = C.create_unicode_buffer(n+1)
                    U.GetWindowTextW(hwnd, title, n+1)
                    if title.value:
                        found.append((w, title.value))  # memory/UI only
            except Halt:
                pass
            return True
        if not U.EnumWindows(visit, 0):
            raise Halt("window_enumeration_failed")
        return found

    def validate(self, window, scope):
        if not self.hotkey_ok or not self.thread.is_alive() or self.emergency.is_set():
            raise Halt("stopped")
        if self.guard and self.guard[2].is_set():
            raise Halt("stopped")
        if U.GetForegroundWindow() != window.handle:
            raise Halt("foreground_changed")
        if self.snapshot(window.handle) != window:
            raise Halt("window_changed")
        absolute = scope.translated(window.client.x, window.client.y)
        if not window.client.contains(absolute):
            raise Halt("invalid_coordinate")
        # Require scope on one physical monitor; windows may be on any monitor.
        # Crossing a display boundary requires selecting a smaller scope.
        info = MonitorInfo()
        info.cbSize = C.sizeof(info)
        r = W.RECT(absolute.x, absolute.y, absolute.x+absolute.w, absolute.y+absolute.h)
        hmon = U.MonitorFromRect(C.byref(r), 0)
        if not hmon or not U.GetMonitorInfoW(hmon, C.byref(info)):
            raise Halt("invalid_monitor")
        m = info.rcMonitor
        if not Rect(m.left,m.top,m.right-m.left,m.bottom-m.top).contains(absolute):
            raise Halt("scope_crosses_monitors")
        # Reject any top-level window above target intersecting the scope,
        # including transparent/layered overlays. Do not capture hidden pixels.
        above = U.GetWindow(window.handle, 3)  # GW_HWNDPREV
        seen = set()
        while above:
            if above in seen:
                raise Halt("window_changed")
            seen.add(above)
            if U.IsWindowVisible(above) and not U.IsIconic(above):
                r = W.RECT()
                if not U.GetWindowRect(above, C.byref(r)):
                    raise Halt("window_changed")
                if Rect(r.left,r.top,r.right-r.left,r.bottom-r.top).overlaps(absolute):
                    raise Halt("scope_occluded")
            above = U.GetWindow(above, 3)

    def capture(self, window, scope):
        self.validate(window, scope)
        r = scope.translated(window.client.x, window.client.y)
        image = ImageGrab.grab(bbox=(r.x,r.y,r.x+r.w,r.y+r.h), all_screens=True, include_layered_windows=True)
        self.validate(window, scope)
        if image.size != (scope.w, scope.h):
            raise Halt("capture_size_changed")
        return np.asarray(image.convert("RGB")).copy()

    def prepare_pointer(self, window, scope, point, stop):
        self.validate(window, scope)
        if stop.is_set() or not scope.contains(Rect(*point, 1, 1)):
            raise Halt("stopped_or_invalid_coordinate")
        # Never combine a user's held buttons/modifiers with our click.
        if any(U.GetAsyncKeyState(k) & 0x8000 for k in (1,2,4,16,17,18,91,92)):
            raise Halt("user_input_active")
        x, y = point[0]+window.client.x, point[1]+window.client.y
        if not U.SetPhysicalCursorPos(x, y):
            raise Halt("cursor_move_failed")
        # Let hover/enter messages settle before the button transition.
        if stop.wait(.10):
            raise Halt("stopped")
        self.validate(window, scope)

    def click(self, window, scope, point, stop):
        self.validate(window, scope)
        if stop.is_set() or not scope.contains(Rect(*point, 1, 1)):
            raise Halt("stopped_or_invalid_coordinate")
        if any(U.GetAsyncKeyState(k) & 0x8000 for k in (1,2,4,16,17,18,91,92)):
            raise Halt("user_input_active")
        x, y = point[0]+window.client.x, point[1]+window.client.y
        p = W.POINT()
        if not U.GetPhysicalCursorPos(C.byref(p)) or (p.x,p.y) != (x,y):
            raise Halt("cursor_changed")
        if U.GetAncestor(U.WindowFromPoint(p), 2) != window.handle:
            raise Halt("click_target_changed")
        if stop.is_set() or self.emergency.is_set():
            raise Halt("stopped")
        events = (Input*2)()
        events[0].mi.dwFlags, events[1].mi.dwFlags = 2, 4
        if U.SendInput(2, events, C.sizeof(Input)) != 2:
            # A partial delivery might leave the button down; release only.
            release = Input()
            release.mi.dwFlags = 4
            U.SendInput(1, C.byref(release), C.sizeof(Input))
            raise Halt("input_delivery_failed")
