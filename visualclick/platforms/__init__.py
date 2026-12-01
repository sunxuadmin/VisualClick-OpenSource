"""The UI depends on this boundary, not directly on platform APIs."""
import sys
from ..core import Halt


def create_desktop():
    if sys.platform != "win32":
        raise Halt("platform_not_supported")
    from .windows import WindowsDesktop
    return WindowsDesktop()
