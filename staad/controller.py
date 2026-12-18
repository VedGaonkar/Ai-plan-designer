"""Read-only OpenSTAADpy bridge and isolated STAAD input file writer."""

import math, hashlib
from pathlib import Path
from core.store import write_new


def connect():
    try:
        from openstaadpy import os_analytical

        model = os_analytical.connect()
    except Exception as e:
        raise RuntimeError(
            "Open one STAAD.Pro 2025 analytical model and install OpenSTAADpy"
        ) from e
    if not model or not str(model.GetApplicationVersion()).startswith("25."):
        raise RuntimeError("Expected STAAD.Pro 2025")
    return model


def snapshot(model, query=None):
    out = dict(
        file=model.GetSTAADFile(),
        version=model.GetApplicationVersion(),
        units=model.GetBaseUnit(),
        nodes=model.Geometry.GetNodeCount(),
        members=model.Geometry.GetMemberCount(),
    )
    if query is not None:
        if len(query) != 3 or not all(type(i) == int and i > 0 for i in query):
            raise ValueError("Supply positive node, member and case IDs")
        node, member, case = query
        api = model.Output
        if not api.AreResultsAvailable():
            raise ValueError("No existing analysis results")
        out.update(
            node=node,
            member=member,
            case=case,
            reactions=api.GetSupportReactions(node, case),
            displacements=api.GetNodeDisplacements(node, case),
            local_end_forces=[api.GetMemberEndForces(member, end, case, 0) for end in (0, 1)],
        )
        if model.GetSTAADFile() != out["file"]:
            raise RuntimeError("Active model changed")
    return out


def export(store, query=None):
    report = snapshot(connect(), query)
    path = store.folder() / "STAAD.json"
    write_new(path, report)
    store.record("staad_read", file=report["file"], query=query)
    return path


def number(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError("Finite numeric value required")
    return str(x)


def identifier(x):
    if type(x) != int or x <= 0:
        raise ValueError("Positive integer ID required")
    return x


def deck(data):
    """Explicit engineer-supplied geometry and optional metric load cases only."""
    if (
        set(data) - {"sections", "materials", "analysis"}
        != {"units", "nodes", "members", "fixed", "cases", "combinations"}
        or data["units"] != "m kN"
    ):
        raise ValueError("Expected m kN deck schema")
    nodes = set()
    members = set()
    pairs = set()
    points = set()
    lines = ["STAAD SPACE", "* JARVIS - REVIEW INPUT ONLY", "UNIT METER KN", "JOINT COORDINATES"]
    for i, x, y, z in data["nodes"]:
        if identifier(i) in nodes or (x, y, z) in points:
            raise ValueError("Duplicate node")
        lines.append(f"{i} " + " ".join(map(number, [x, y, z])))
        nodes.add(i)
        points.add((x, y, z))
    lines.append("MEMBER INCIDENCES")
    for i, a, b in data["members"]:
        pair = frozenset((identifier(a), identifier(b)))
        if identifier(i) in members or len(pair) != 2 or not pair <= nodes or pair in pairs:
            raise ValueError("Invalid member")
        lines.append(f"{i} {a} {b}")
        members.add(i)
        pairs.add(pair)
    if not members:
        raise ValueError("Provide explicit member geometry")
    sections = data.get("sections", [])
    materials = data.get("materials", [])
    if bool(sections) != bool(materials):
        raise ValueError("Provide sections and material definitions together")
    if sections:
        assigned = set()
        names = set()
        import re

        lines.append("DEFINE MATERIAL START")
        for name, e, nu, density in materials:
            if not re.fullmatch("[A-Z][A-Z0-9]{0,11}", name) or name in names:
                raise ValueError("Use unique uppercase material IDs")
            names.add(name)
            for v in (e, nu, density):
                number(v)
            if e <= 0 or density <= 0 or not -1 < nu < 0.5:
                raise ValueError("Check isotropic material data")
            lines.extend(
                [
                    "ISOTROPIC " + name,
                    "E " + number(e),
                    "POISSON " + number(nu),
                    "DENSITY " + number(density),
                ]
            )
        lines.extend(["END DEFINE MATERIAL", "MEMBER PROPERTY"])
        constants = ["CONSTANTS"]
        for i, y, z, name in sections:
            if identifier(i) not in members or i in assigned or name not in names:
                raise ValueError("Check member and material IDs")
            number(y)
            number(z)
            if min(y, z) <= 0:
                raise ValueError("Section sizes must be positive")
            lines.append(f"{i} PRIS YD {y} ZD {z}")
            constants.append(f"MATERIAL {name} MEMB {i}")
            assigned.add(i)
        if assigned != members:
            raise ValueError("Missing member sections")
        lines.extend(constants)
    if data["fixed"]:
        lines.append("SUPPORTS")
    for i in data["fixed"]:
        if identifier(i) not in nodes:
            raise ValueError("Unknown support")
        lines.append(f"{i} FIXED")
    cases = set()
    combos = set()
    for case, loads in data["cases"]:
        if identifier(case) in cases or not loads:
            raise ValueError("Invalid primary case")
        cases.add(case)
        lines.extend([f"LOAD {case}", "JOINT LOAD"])
        for i, axis, force in loads:
            if identifier(i) not in nodes or axis not in ("FX", "FY", "FZ", "MX", "MY", "MZ"):
                raise ValueError("Invalid joint load")
            lines.append(f"{i} {axis} {number(force)}")
    for case, factors in data["combinations"]:
        if identifier(case) in cases | combos or not factors:
            raise ValueError("Invalid combination")
        combos.add(case)
        lines.append(f"LOAD COMB {case}")
        for i, f in factors:
            if identifier(i) not in cases:
                raise ValueError("Unknown load case")
            lines.append(f"{i} {number(f)}")
    if type(data.get("analysis", False)) != bool:
        raise ValueError("Specify analysis as true or false")
    if data.get("analysis"):
        if not sections or not cases or not data["fixed"]:
            raise ValueError("Analysis requires explicit sections, cases and fixed supports")
        lines.append("PERFORM ANALYSIS")
    if any(len(s) > 70 for s in lines):
        raise ValueError("STAAD record too wide")
    return "\n".join(lines + ["FINISH", ""])


def stage(data, store, confirm):
    content = deck(data)
    if confirm(content) is not True:
        raise PermissionError("STAAD deck declined")
    folder = store.folder()
    store.record("approved_new_deck", criteria=data, folder=folder.name)
    with (folder / "Review.std").open("x", encoding="ascii") as file:
        file.write(content)
    write_new(folder / "criteria.json", data)
    return folder / "Review.std"


def analyze(model, store, confirm):
    """One approved run on a freshly staged, unchanged deck. Never save the active model."""
    path = Path(model.GetSTAADFile()).resolve(strict=True)
    if path.parent.parent != store.out.resolve() or path.name != "Review.std":
        raise PermissionError("Only a JARVIS staged working deck can be analysed")
    import json

    data = json.loads((path.parent / "criteria.json").read_text(encoding="utf8"))
    content = path.read_bytes()
    if not data.get("analysis") or content.decode("ascii").replace("\r\n", "\n") != deck(data):
        raise PermissionError("Analysis was not included or deck differs from criteria")
    if any(p.name not in ("Review.std", "criteria.json") for p in path.parent.iterdir()):
        raise PermissionError(
            "Analysis requires a fresh folder with no previous results or other files"
        )
    if model.GetBaseUnit() != "Metric":
        raise ValueError("Metric STAAD base units required")
    digest = hashlib.sha256(content).hexdigest()
    if confirm(path, digest) is not True:
        raise PermissionError("Analysis declined")
    if Path(model.GetSTAADFile()).resolve() != path or path.read_bytes() != content:
        raise PermissionError("Model changed")
    with (path.parent / "before-analysis.bak").open("xb") as f:
        f.write(content)
    store.record("analysis_requested", file=str(path), sha256=digest)
    code = model.AnalyzeEx(0, 0, 1)
    store.record("analysis_return", file=str(path), code=code)
    return code
