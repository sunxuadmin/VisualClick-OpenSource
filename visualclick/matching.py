"""Conservative template matching, no OCR or network calls."""
import cv2
import numpy as np
from .core import Halt, Match, Rect


def match_template(frame, template, threshold=0.93, ambiguity=0.03):
    if not 0.90 <= threshold <= 0.999 or not 0.01 <= ambiguity <= 0.20:
        raise Halt("invalid_threshold")
    if frame.ndim != 3 or template.ndim != 3 or frame.shape[2] != 3 or template.shape[2] != 3:
        raise Halt("invalid_image")
    h, w = template.shape[:2]
    if min(h, w) < 8 or h > frame.shape[0] or w > frame.shape[1]:
        raise Halt("invalid_template")
    gray = cv2.cvtColor(template, cv2.COLOR_RGB2GRAY)
    if gray.std() < 8:
        raise Halt("featureless_template")
    scores = cv2.matchTemplate(frame, template, cv2.TM_CCOEFF_NORMED)
    if not np.isfinite(scores).all():
        raise Halt("invalid_score")
    _, best, _, (x, y) = cv2.minMaxLoc(scores)
    if best < threshold:
        raise Halt("low_confidence")
    # Only suppress a tiny same-peak neighborhood; close independent buttons
    # still count as ambiguity. Broad/flat peaks deliberately fail closed.
    other = scores.copy()
    radius = 2
    other[max(0,y-radius):y+radius+1, max(0,x-radius):x+radius+1] = -1
    runner = float(other.max())
    if runner >= threshold or best - runner < ambiguity:
        raise Halt("ambiguous")
    return Match(Rect(x, y, w, h), float(best), runner)
