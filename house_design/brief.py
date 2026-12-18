import re, math

LENGTHS = ("width", "depth", "front", "rear", "left", "right", "height", "hall")
COUNTS = ("floors", "bedrooms", "bathrooms", "parking")
FLAGS = ("kitchen", "living", "dining", "balcony", "terrace")
TEXT = (
    "name",
    "road",
    "north",
    "orientation",
    "stair",
    "budget",
    "jurisdiction",
    "regulations",
    "occupancy",
    "vastu",
)
FIELDS = (*LENGTHS, *COUNTS, *FLAGS, *TEXT, "shape", "display")
UNITS = {"ft": 0.3048, "feet": 0.3048, "m": 1, "mm": 0.001, "cm": 0.01, "in": 0.0254}


def metres(value):
    if isinstance(value, str):
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(ft|feet|m|mm|cm|in)", value.strip().lower())
        if not m:
            raise ValueError("Provide a length with units, e.g. 35 ft or 10.668 m")
        value = float(m[1]) * UNITS[m[2]]
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0 or value > 1000:
        raise ValueError("Length must be finite and between 0 and 1000 m")
    return round(value, 6)


def validate(data, complete=False):
    if type(data) != dict or set(data) - set(FIELDS):
        raise ValueError("Unknown brief field")
    b = {}
    for key, v in data.items():
        if key in LENGTHS:
            v = metres(v)
            if key in ("width", "depth", "height", "hall") and v <= 0:
                raise ValueError(key + " must be positive")
        elif key in COUNTS:
            if type(v) != int or not (0 if key == "parking" else 1) <= v <= {
                "floors": 6,
                "parking": 1,
            }.get(key, 18):
                raise ValueError("Unsupported count for " + key)
        elif key in FLAGS:
            if type(v) != bool:
                raise ValueError(key + " requires yes or no")
        else:
            if (
                type(v) != str
                or re.search(r"sk-[\w-]{10,}", v)
                or not v.strip()
                or len(v) > 220
                or not v.isprintable()
                or v.strip()[0] in "=+-@"
            ):
                raise ValueError("Invalid text for " + key)
            v = v.strip()
            if key == "shape" and v != "rectangle":
                raise ValueError("Only rectangular sites supported")
            if key == "display" and v not in ("m", "ft"):
                raise ValueError("Use m or ft for display")
        b[key] = v
    for total, a, c in [("width", "left", "right"), ("depth", "front", "rear")]:
        if total in b and b[total] <= b.get(a, 0) + b.get(c, 0):
            raise ValueError("Setbacks consume plot " + total)
    if complete and missing(b):
        raise ValueError("Please supply " + ", ".join(missing(b)))
    return b


def missing(b):
    return [k for k in FIELDS if k not in b]


def from_strings(items):
    patch = {}
    for k, v in items.items():
        if not isinstance(v, str):
            raise ValueError("Expected text values")
        v = v.strip()
        if k in FLAGS:
            if v.lower() not in ("yes", "no", "true", "false"):
                raise ValueError(k + " needs yes/no")
            v = v.lower() in ("yes", "true")
        elif k in COUNTS:
            v = int(v)
        elif k in LENGTHS:
            v = metres(v)
        elif k in ("shape", "display"):
            v = v.lower()
        patch[k] = v
    return validate(patch)
