from docx import Document
from docx.shared import Pt, Inches, RGBColor
from pptx import Presentation
from pptx.util import Inches as Inch, Pt as Size
from pptx.dml.color import RGBColor as Color
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE


def report(path, plan=None):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11)
    sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1)
    for name, size in [("Normal", 12), ("Heading 1", 15), ("Title", 18)]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.1
    sec.footer.paragraphs[0].text = (
        "JARVIS    /    Concept study    /    Qualified review required before construction"
    )
    doc.add_heading("House design review", 0)
    b = plan["brief"] if plan else {}
    doc.add_paragraph(
        b.get("name", "[Project and client]")
        + "   |   Option "
        + (plan["option"] if plan else "[layout]")
    )
    doc.add_heading("Site and brief", 1)
    table = doc.add_table(rows=0, cols=2)
    table.style = "Table Grid"

    def row(key, value):
        a, c = table.add_row().cells
        a.text = key
        c.text = str(value)

    row(
        "Plot and frontage",
        f'{b["width"]:.3f} × {b["depth"]:.3f} m, {b["road"]}' if b else "[Width, depth and road]",
    )
    row("Occupancy", b.get("occupancy", "[Household requirements]"))
    row("Jurisdiction", b.get("jurisdiction", "[Authority and location]"))
    row("Applicable rules", b.get("regulations", "[Bylaws, references and revisions]"))
    row("Budget", b.get("budget", "[Currency and limit]"))
    if plan:
        row("Gross zone area", f'{plan["metrics"]["gross_zones_m2"]:.2f} m² including open zones')
        row("Levels", b["floors"])
        for key in ("north", "orientation", "stair", "vastu"):
            row(key.title(), b[key])
    doc.add_heading("Specification and cost review", 1)
    doc.add_paragraph(
        "Record the selected wall build-up, floor finishes, roof system and opening types here. Confirm wet areas, service routes and accessible clearances with the design team."
    )
    doc.add_paragraph(
        "Attach verified measurements and dated local quotations to the BOQ. Identify exclusions and reconcile the direct cost with the client budget."
    )
    doc.add_heading("Before proceeding", 1)
    doc.add_paragraph(
        "Confirm surveyed boundaries, setbacks, parking access, stair geometry, daylight, ventilation and fire provisions. Obtain a qualified structural design and local authority review. This concept does not establish compliance or structural safety."
    )
    doc.add_paragraph("Reviewer ____________________     Date _____________")
    if plan:
        doc.add_page_break()
        doc.add_heading("Room schedule", 1)
        doc.add_paragraph(
            "Dimensions follow zone boundaries and exclude wall thickness. Orientation, Vastu and local regulations require separate review."
        )
        for level in plan["levels"]:
            doc.add_heading("Level " + str(level["index"]), 1)
            t = doc.add_table(rows=0, cols=4)
            t.style = "Table Grid"
            for values in [["Zone", "Width (m)", "Depth (m)", "Area (m²)"]] + [
                [r["name"], f'{r["w"]:.2f}', f'{r["d"]:.2f}', f'{r["w"]*r["d"]:.2f}']
                for r in level["rooms"]
            ]:
                for cell, value in zip(t.add_row().cells, values):
                    cell.text = value
                    cell.paragraphs[0].paragraph_format.space_after = Pt(1)
                    cell.paragraphs[0].runs[0].font.size = Pt(10)

    with path.open("xb") as f:
        doc.save(f)
    return path


def presentation(path, plan):
    deck = Presentation()
    deck.slide_width = Inch(13.333)
    deck.slide_height = Inch(7.5)
    for floor in plan["levels"]:
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = Color.from_string("102536")

        def box(x, y, w, h, text, pt, color="FFFFFF", fill=None):
            shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inch(x), Inch(y), Inch(w), Inch(h))
            shape.line.fill.background()
            if fill:
                shape.fill.solid()
                shape.fill.fore_color.rgb = Color.from_string(fill)
            else:
                shape.fill.background()
            tf = shape.text_frame
            tf.clear()
            tf.auto_size = MSO_AUTO_SIZE.NONE
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = text
            p.alignment = PP_ALIGN.CENTER if fill else PP_ALIGN.LEFT
            p.font.name = "Calibri"
            p.font.size = Size(pt)
            p.font.color.rgb = Color.from_string(color)

        box(0.8, 0.55, 5.4, 0.55, "JARVIS   /   OPTION " + plan["option"], 16, "72DEC6")
        box(0.8, 1.5, 5.4, 1, "Level " + str(floor["index"]), 42)
        box(
            0.8,
            2.75,
            5.4,
            0.95,
            f'{plan["width"]:.2f} × {plan["depth"]:.2f} m\n{plan["metrics"]["envelope_m2"]:.1f} m² gross envelope',
            22,
        )
        box(
            0.8,
            4.25,
            5.25,
            1.35,
            "The road is along the lower edge. Room areas include space for walls. Verify clear dimensions and access.",
            18,
        )
        box(0.8, 6.4, 5.4, 0.5, "Concept only. Professional review required.", 14, "A8C4CF")
        scale = min(6.2 / plan["depth"], 6 / plan["width"])
        for r in floor["rooms"]:
            width = r["w"] * scale
            depth = r["d"] * scale
            box(
                9.45 - plan["width"] * scale / 2 + r["x"] * scale,
                3.75 + plan["depth"] * scale / 2 - (r["y"] + r["d"]) * scale,
                width - 0.015,
                depth - 0.015,
                r["name"] + "\n" + f'{r["w"]*r["d"]:.1f} m²',
                max(6, min(15, width * 10, depth * 20)),
                "102536",
                "78DAC5" if r["name"] in ("Hall", "Stair") else "E1EEF2",
            )
    with path.open("xb") as f:
        deck.save(f)
    return path
