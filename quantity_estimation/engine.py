"""SI measurements by work item. No implicit market or design factors."""

from math import prod, isfinite
from datetime import date

ITEMS = {
    "Excavation": ("m³", "Length × width × depth"),
    "PCC": ("m³", "Area × thickness"),
    "RCC": ("m³", "Net area × thickness"),
    "Reinforcement": ("kg", "Bar length × kg/m"),
    "Formwork": ("m²", "Contact length × height"),
    "Masonry": ("m³", "Net wall area × thickness"),
    "Plaster": ("m²", "Net face area × faces"),
    "Flooring": ("m²", "Net measured floor area"),
    "Waterproofing": ("m²", "Net treated area"),
    "Painting": ("m²", "Net painted area"),
    "Doors": ("each", "Opening count incl. entry"),
    "Windows": ("each", "Window count"),
    "Plumbing": ("point", "Verified point count"),
    "Electrical": ("point", "Verified point count"),
}


def count(x):
    if type(x) not in (int, float) or not isfinite(x) or x < 0:
        raise ValueError("Nonnegative quantity required")
    return x


def measure(name, rows):
    n = ITEMS[name][1].count("×") + 1
    values = []
    for row in rows:
        if len(row) != n:
            raise ValueError(ITEMS[name][1])
        v = count(prod(count(x) for x in row))
        if ITEMS[name][0] in ("each", "point") and v != int(v):
            raise ValueError("Whole units required")
        values.append(v)
    return count(sum(values)) if values else None


def estimate(plan=None, measurements=None, rates=None):
    measurements = measurements or {}
    rates = rates or {}
    if (set(measurements) | set(rates)) - set(ITEMS):
        raise ValueError("Unknown cost item")
    auto = {}
    if plan:
        m = plan["metrics"]
        auto = {
            "Doors": m["doors"],
            "Windows": m["windows"],
            "Flooring": round(
                m["enclosed_zones_m2"]
                - sum(
                    r["w"] * r["d"]
                    for l in plan["levels"]
                    for r in l["rooms"]
                    if r["name"] == "Stair"
                ),
                3,
            ),
        }
    result = []
    for name, (unit, basis) in ITEMS.items():
        qty = measure(name, measurements[name]) if name in measurements else auto.get(name)
        if name not in measurements and name in auto:
            basis = "Gross indoor zones less stair" if name == "Flooring" else "Concept • " + basis
        r = rates.get(name)
        if r is not None:
            if set(r) != {"material", "hours", "wage", "source", "location", "date"}:
                raise ValueError("Complete rate metadata required")
            date.fromisoformat(r["date"])
            for k in ("source", "location", "date"):
                if (
                    type(r[k]) != str
                    or not r[k].strip()
                    or r[k].strip()[0] in "=+-@"
                    or len(r[k]) > 140
                ):
                    raise ValueError("Invalid rate metadata")
            for k in ("material", "hours", "wage"):
                count(r[k])
        price = count(r["material"] + r["hours"] * r["wage"]) if r else None
        result.append(
            dict(
                name=name,
                unit=unit,
                basis=basis,
                quantity=qty,
                rate=r,
                total=count(qty * price) if qty is not None and price is not None else None,
            )
        )
    return result
