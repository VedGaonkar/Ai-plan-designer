"""Rectangular zoning studies. Coordinates in metres, road at local y=0."""

from dataclasses import dataclass, asdict
from math import isfinite, isclose
from .brief import validate


@dataclass(frozen=True)
class Room:
    name: str
    x: float
    y: float
    w: float
    d: float

    @property
    def area(self):
        return self.w * self.d


def check(rooms, w, d):
    for i, r in enumerate(rooms):
        if not all(map(isfinite, [r.x, r.y, r.w, r.d])) or min(r.x, r.y) < 0 or min(r.w, r.d) < 1:
            raise ValueError("Invalid zone dimensions for " + r.name)
        if r.x + r.w > w + 1e-6 or r.y + r.d > d + 1e-6:
            raise ValueError("Zone outside buildable area")
        for s in rooms[:i]:
            if (
                min(s.x + s.w, r.x + r.w) - max(s.x, r.x) > 1e-6
                and min(s.y + s.d, r.y + r.d) - max(s.y, r.y) > 1e-6
            ):
                raise ValueError("Room overlap")
    if not isclose(sum(r.area for r in rooms), w * d, abs_tol=1e-6):
        raise ValueError("Unallocated floor area")


def options(brief):
    b = validate(brief, True)
    w = b["width"] - b["left"] - b["right"]
    d = b["depth"] - b["front"] - b["rear"]
    n = b["floors"]
    if n == 1 and b["balcony"]:
        raise ValueError("Balcony needs an upper level")
    if b["hall"] < 1 or (w - b["hall"]) * 0.44 < 1.8 or d < 4:
        raise ValueError("Envelope too small for this two-bay concept")
    if n > 1 and b["stair"].lower() not in ("straight", "straight flight"):
        raise ValueError("Only straight stair reservations supported")
    levels = [[] for _ in range(n)]
    for key in ["living", "kitchen", "dining"]:
        if b[key]:
            levels[0].append(key.title())
    for key in ["bedrooms", "bathrooms"]:
        for i in range(b[key]):
            levels[(i + 1) % n].append(key[:-1].title() + " " + str(i + 1))
    if b["balcony"]:
        levels[1].insert(0, "Balcony")
    if b["terrace"]:
        levels[-1].append("Terrace")

    def scheme(label, split):
        hall = b["hall"]
        a = (w - hall) * split
        floors = []
        windows = doors = 0
        enclosed = circulation = front_beds = 0
        for z, names in enumerate(levels):
            rooms = [Room("Hall", a, 0, hall, d)]
            core = n > 1
            stair_depth = min(d * 0.48, 4.8)
            if core:
                if stair_depth < 3:
                    raise ValueError("Insufficient depth for stair zone")
                rooms.append(Room("Stair", 0, d - stair_depth, a, stair_depth))
            left = []
            right = []
            if z == 0 and b["parking"]:
                right.append("Parking")

            # Assign each next room to the less occupied bay by nominal depth.
            def weight(s):
                return {"Parking": 5, "Balcony": 2, "Living": 4}.get(
                    s, 2 if s.startswith("Bath") else 3
                )

            dl = d - (stair_depth if core else 0)
            for s in names:
                if (sum(map(weight, left)) + weight(s)) / dl <= (
                    sum(map(weight, right)) + weight(s)
                ) / d:
                    left.append(s)
                else:
                    right.append(s)
            if label == "B":
                for group in (left, right):
                    group.sort(
                        key=lambda s: (
                            0 if s in ("Parking", "Balcony") else 1 if s.startswith("Bed") else 2
                        )
                    )
            for x, width, depth, group in [(0, a, dl, left), (a + hall, w - a - hall, d, right)]:
                group = group or ["Unassigned"]
                y = 0
                if group[0] == "Parking":
                    if width < 2.5 or depth < 5:
                        raise ValueError("Parking reservation does not fit")
                    rooms.append(Room("Parking", x, 0, width, 5))
                    y = 5
                    group = group[1:] or ["Unassigned"]

                # Limit sparse storeys instead of stretching small rooms to fill a bay.
                def preferred(s):
                    if s.startswith("Bath"):
                        return 2.3
                    if s == "Balcony":
                        return 1.9
                    if s.startswith("Bed"):
                        return 4.6
                    if s in ("Unassigned", "Terrace"):
                        return depth
                    return 5 if s == "Living" else 4

                available = depth - y
                desired = sum(map(preferred, group))
                if available - desired >= 1.5:
                    sizes = [preferred(s) for s in group] + [available - desired]
                    group = group + ["Unassigned"]
                else:
                    sizes = [preferred(s) * available / desired for s in group]
                for s, length in zip(group, sizes):
                    if length < (
                        1.45 if s.startswith("Bath") or s in ("Balcony", "Unassigned") else 2.2
                    ):
                        raise ValueError(
                            "Insufficient depth for "
                            + s
                            + " in option "
                            + label
                            + ". Reduce the brief or enlarge the envelope."
                        )
                    rooms.append(Room(s, x, y, width, length))
                    y += length
            check(rooms, w, d)
            circulation += sum(r.area for r in rooms if r.name in ("Hall", "Stair"))
            enclosed += sum(
                r.area
                for r in rooms
                if r.name not in ("Terrace", "Balcony", "Parking", "Unassigned")
            )
            front_beds += sum(r.name.startswith("Bed") and r.y == 0 for r in rooms)
            walls = []
            openings = []

            def wall(x1, y1, x2, y2):
                walls.append([x1, y1, x2, y2])

            def gap(x, y, size, kind, vertical=True):
                openings.append(dict(x=x, y=y, size=size, kind=kind, vertical=vertical))

            wall(0, d, w, d)
            for r in rooms:
                if r.name == "Hall":
                    if z == 0:
                        gap(a, 0, hall, "Entry", False)
                    else:
                        wall(a, 0, a + hall, 0)
                    continue
                if r.name != "Parking":
                    wall(r.x, r.y, r.x + r.w, r.y)
                inner = a if r.x == 0 else a + hall
                outer = 0 if r.x == 0 else w
                gap(
                    inner,
                    r.y + r.d / 2 - 0.45,
                    0.9,
                    "Access" if r.name in ("Unassigned", "Stair") else "Door",
                )
                wall(inner, r.y, inner, r.y + r.d / 2 - 0.45)
                wall(inner, r.y + r.d / 2 + 0.45, inner, r.y + r.d)
                if r.name in ("Stair", "Parking", "Terrace", "Balcony", "Unassigned"):
                    wall(outer, r.y, outer, r.y + r.d)
                else:
                    size = min(1.2, r.d * 0.6)
                    yy = r.y + (r.d - size) / 2
                    wall(outer, r.y, outer, yy)
                    gap(outer, yy, size, "Window")
                    wall(outer, yy + size, outer, r.y + r.d)
            windows += sum(o["kind"] == "Window" for o in openings)
            doors += sum(o["kind"] in ("Door", "Entry") for o in openings)
            floors.append(
                dict(index=z, rooms=[asdict(r) for r in rooms], walls=walls, openings=openings)
            )
        return dict(
            option=label,
            brief=b,
            width=w,
            depth=d,
            levels=floors,
            metrics=dict(
                plot_m2=b["width"] * b["depth"],
                envelope_m2=w * d,
                gross_zones_m2=w * d * n,
                enclosed_zones_m2=enclosed,
                circulation_m2=circulation,
                utilization_pct=100 * (enclosed - circulation) / (w * d * n),
                windows=windows,
                doors=doors,
                front_bedrooms=front_beds,
                hall_m=hall,
                spare_m2=sum(
                    r["w"] * r["d"]
                    for level in floors
                    for r in level["rooms"]
                    if r["name"] == "Unassigned"
                ),
            ),
            notes=[
                "Concept only. Qualified review required before construction.",
                "Road at bottom. North and preferences recorded only. No statutory or Vastu checks.",
                "Gross zoning includes open and unassigned space. Edges are zero-thickness.",
                "Nominal doors and side windows. Verify daylight, ventilation, privacy, egress and accessibility.",
                "Stair marks are symbolic. No rise, run, clearance or structural design.",
            ],
        )

    return [scheme("A", 0.5), scheme("B", 0.44)]


def compare(plans):
    lines = []
    for p in plans:
        m = p["metrics"]
        lines.append(
            (
                "Option "
                + p["option"]
                + "   |   {envelope_m2:.1f} m² footprint   |   {utilization_pct:.1f}% assigned room area\n"
                "{circulation_m2:.1f} m² circulation   •   {hall_m:.2f} m hall   •   {front_bedrooms} street-facing bedrooms\n"
                "{spare_m2:.1f} m2 unassigned. {windows} side windows for daylight and air. Cross-ventilation and step-free routes unverified."
            ).format(**m)
        )
    return "\n\n".join(lines)
