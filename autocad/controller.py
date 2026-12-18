from pathlib import Path
from uuid import uuid4
import shutil


def dwg(source, confirmed=False):
    if confirmed is not True:
        raise PermissionError("Confirm opening a separate copy in AutoCAD")
    from win32com.client import GetActiveObject

    app = GetActiveObject("AutoCAD.Application.25.1")
    if not str(app.Version).startswith("25.1"):
        raise RuntimeError("Expected AutoCAD 2026")
    source = Path(source).resolve(strict=True)
    if source.suffix.lower() != ".dxf":
        raise ValueError("Expected DXF")
    folder = source.parent / ("CAD-" + uuid4().hex)
    folder.mkdir()
    clone = folder / "input.dxf"
    shutil.copy2(source, clone)
    doc = app.Documents.Open(str(clone))
    dest = folder / "Concept.dwg"
    try:
        doc.SaveAs(str(dest), 64)  # ac2018_dwg
    finally:
        doc.Close(False)
    if not dest.is_file():
        raise RuntimeError("No DWG returned by AutoCAD")
    return dest
