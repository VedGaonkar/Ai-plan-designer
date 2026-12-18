"""Model space in metres, with dimension overrides and a paper view per storey."""

from pathlib import Path
import ezdxf
from ezdxf import units
from ezdxf.enums import TextEntityAlignment


def draw(plan, dest):
    dest = Path(dest)
    if dest.exists():
        raise FileExistsError(dest)
    doc = ezdxf.new("R2018", setup=True, units=units.M)
    model = doc.modelspace()
    for name, color in dict(
        SITE=8, WALL=7, DOOR=3, GLASS=4, STAIR=2, LABEL=7, DIMS=6, SECTION=5
    ).items():
        doc.layers.add(name, color=color)
    b = plan["brief"]
    w, d, h = plan["width"], plan["depth"], b["height"]
    factor = 1 / 0.3048 if b["display"] == "ft" else 1

    def label(pt, text, size=0.20):
        model.add_text(text, height=size, dxfattribs={"layer": "LABEL"}).set_placement(
            pt, align=TextEntityAlignment.MIDDLE_CENTER
        )

    def line(a, c, layer="WALL"):
        model.add_line(a, c, dxfattribs={"layer": layer})

    def rect(x, y, width, depth, layer):
        model.add_lwpolyline(
            [(x, y), (x + width, y), (x + width, y + depth), (x, y + depth)],
            close=True,
            dxfattribs={"layer": layer},
        )

    def dimension(p, q, base, angle):
        model.add_linear_dim(
            base=base,
            p1=p,
            p2=q,
            angle=angle,
            dimstyle="EZDXF",
            override={
                "dimlfac": factor,
                "dimtxt": 0.18,
                "dimasz": 0.12,
                "dimdec": 2,
                "dimpost": "<> " + b["display"],
                "dimscale": 1,
            },
            dxfattribs={"layer": "DIMS"},
        ).render()

    def sheet(i, center, span):
        layout = doc.layouts.new("J-" + str(i).zfill(2))
        layout.page_setup(size=(420, 297), margins=(10, 10, 10, 10), units="mm")
        layout.add_viewport(
            center=(200, 138), size=(390, 265), view_center_point=center, view_height=span
        )

    for level in plan["levels"]:
        i = level["index"]
        x0 = i * (b["width"] + 7)
        rect(x0 - b["left"], -b["front"], b["width"], b["depth"], "SITE")
        label((x0 + w / 2, -b["front"] - 0.55), "ROAD  /  " + b["road"][:32])
        label(
            (x0 + w / 2, d + b["rear"] + 1.65),
            f"JARVIS   /   {plan['option']}   /   LEVEL {i:02}   /   CONCEPT ONLY",
            0.29,
        )
        dimension((x0, d), (x0 + w, d), (x0, d + b["rear"] + 0.72), 0)
        dimension((x0, 0), (x0, d), (x0 - b["left"] - 0.7, 0), 90)
        for x, y, u, v in level["walls"]:
            line((x0 + x, y), (x0 + u, v))
        for o in level["openings"]:
            x = x0 + o["x"]
            y = o["y"]
            s = o["size"]
            if o["kind"] == "Access":
                continue
            if o["kind"] == "Window":
                for off in [-0.04, 0.04]:
                    line((x + off, y), (x + off, y + s), "GLASS")
            elif o["vertical"]:
                sign = -1 if x < x0 + w / 2 else 1
                line((x, y), (x + sign * s, y), "DOOR")
                model.add_arc(
                    (x, y),
                    s,
                    0 if sign == 1 else 90,
                    90 if sign == 1 else 180,
                    dxfattribs={"layer": "DOOR"},
                )
            else:
                label((x + s / 2, y - 0.24), "ENTRY", 0.14)
        for r in level["rooms"]:
            x = x0 + r["x"]
            y = r["y"]
            a = r["w"]
            l = r["d"]
            cx = x + a / 2
            cy = y + l / 2
            if r["name"] == "Stair":
                for k in range(12):
                    yy = y + l * (0.08 + k * 0.045)
                    line((x + 0.2, yy), (x + a - 0.2, yy), "STAIR")
                cy = y + l * 0.78
            label((cx, cy + 0.16), r["name"], min(0.21, a / (len(r["name"]) + 1)))
            label(
                (cx, cy - 0.16),
                f"{a*factor:.2f} x {l*factor:.2f} " + b["display"],
                min(0.15, a / 16),
            )
        sheet(
            i + 1,
            (x0 - b["left"] + b["width"] / 2, b["depth"] / 2 - b["front"] + 0.45),
            max(b["depth"] + 5, (b["width"] + 5) / 1.45),
        )
    n = len(plan["levels"])
    base = -b["front"] - h * n - 6
    for x0, width, title in [
        (0, w, "FRONT ELEVATION"),
        (w + 5, d, "LONGITUDINAL SECTION / STAIR BAY"),
    ]:
        rect(x0, base, width, h * n, "SECTION")
        for i, level in enumerate(plan["levels"]):
            y = base + i * h
            line((x0, y), (x0 + width, y), "SECTION")
            label((x0 - 0.85, y), f"+{i*h:.2f} m", 0.16)
            for r in level["rooms"]:
                if x0 == 0 and r["y"] == 0:
                    if r["name"] == "Parking" or (r["name"] == "Hall" and i == 0):
                        rect(r["x"], y, r["w"], h * 0.76, "DOOR")
                    elif r["name"] == "Balcony":
                        line((r["x"], y + h * 0.32), (r["x"] + r["w"], y + h * 0.32), "SECTION")
                elif x0 > 0 and r["x"] == 0:
                    line((x0 + r["y"], y), (x0 + r["y"], y + h), "SECTION")
                    if r["name"] == "Stair" and i < n - 1:
                        line((x0 + r["y"], y), (x0 + d, y + h), "STAIR")
                    else:
                        label((x0 + r["y"] + r["d"] / 2, y + h / 2), r["name"], 0.16)
        label((x0 + width / 2, base - 0.75), title + "   /   SCHEMATIC", 0.23)
    sheet(n + 1, ((w + 5 + d) / 2, base + h * n / 2), max(h * n + 4, (w + d + 10) / 1.45))
    doc.layouts.delete("Layout1")
    doc.set_modelspace_vport(
        height=b["depth"] + h * n + 15, center=((n * (b["width"] + 7) - 7) / 2, (base + d) / 2)
    )
    with dest.open("xt", encoding="utf8") as stream:
        doc.write(stream)
    audit = ezdxf.readfile(dest).audit()
    if audit.errors:
        raise RuntimeError("DXF audit failed")
    return dest
