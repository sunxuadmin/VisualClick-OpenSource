"""Local-only settings and task data. Never restore a running authorization."""
import base64
import io
import json
import math
import os
from pathlib import Path
import tempfile
import numpy as np
from PIL import Image
from .core import Halt, Rect


def data_dir():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home()/".local"/"share"))
    return base/"VisualClickOpenSource"


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".visualclick-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save_task(path, scope, template, dpi, size, threshold, interval):
    data = io.BytesIO()
    Image.fromarray(template).save(data, format="PNG")
    value = dict(schema=1, scope=[scope.x,scope.y,scope.w,scope.h],
                 template=base64.b64encode(data.getvalue()).decode("ascii"),
                 dpi=dpi, size=list(size), threshold=threshold, interval=interval)
    validate_task(value)
    write_json(path, value)


def validate_task(value):
    try:
        if set(value) != {"schema","scope","template","dpi","size","threshold","interval"} or value["schema"] != 1:
            raise ValueError()
        scope = Rect(*value["scope"])
        size = value["size"]
        if len(size) != 2 or any(type(v) is not int or not 1 <= v <= 16384 for v in size):
            raise ValueError()
        if not Rect(0,0,*size).contains(scope) or not 48 <= value["dpi"] <= 480:
            raise ValueError()
        threshold, interval = float(value["threshold"]), float(value["interval"])
        if not .90 <= threshold <= .999 or not 1 <= interval <= 60 or not math.isfinite(interval):
            raise ValueError()
        raw = base64.b64decode(value["template"], validate=True)
        if len(raw) > 4_000_000:
            raise ValueError()
        with Image.open(io.BytesIO(raw)) as image:
            if image.format != "PNG" or image.width > scope.w or image.height > scope.h or image.width*image.height > 4_000_000:
                raise ValueError()
            template = np.asarray(image.convert("RGB")).copy()
        from .matching import match_template
        match_template(template, template, threshold)
        return scope, template, value["dpi"], tuple(size), threshold, interval
    except Exception as exc:
        raise Halt("invalid_task") from exc


def load_task(path):
    path = Path(path)
    if path.stat().st_size > 6_000_000:
        raise Halt("invalid_task")
    return validate_task(json.loads(path.read_text(encoding="utf-8")))
