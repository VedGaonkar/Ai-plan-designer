"""Optional local Office smoke. Opens only test outputs, discards synthetic edits."""

from pathlib import Path
from tempfile import mkdtemp
import json
from config import ROOT
from core.session import Session
from win32com.client import DispatchEx
from win32com.client import GetActiveObject


def run():
    tmp = Path(mkdtemp(dir=ROOT.parent))
    print(tmp, flush=True)
    s = Session(tmp)
    s.replace(json.loads((ROOT / "examples/brief.json").read_text()))
    folder = s.output(0, lambda p: True)
    excel = DispatchEx("Excel.Application")
    try:
        print("Excel", excel.Version, flush=True)
        book = excel.Workbooks.Open(str(folder / "BOQ.xlsx"), UpdateLinks=0, ReadOnly=True)
        try:
            summary = book.Worksheets("Summary")
            assert summary.Range("F20").Value == "Incomplete"
            for i in range(6, 20):
                book.Worksheets("Takeoff").Cells(i, 4).Value = 2
                book.Worksheets("Rates").Range(f"C{i}:H{i}").Value = (
                    (3, 4, 5, "Synthetic", "Test", 45000),
                )
            excel.Calculate()
            print("Synthetic total", summary.Range("E20").Value, flush=True)
            assert summary.Range("E20").Value == 644
            book.Worksheets("Rates").Range("C6").Value = 4
            excel.Calculate()
            assert summary.Range("E20").Value == 646
            book.Worksheets("Rates").Range("F6").ClearContents()
            excel.Calculate()
            assert summary.Range("F20").Value == "Incomplete"
        finally:
            book.Close(False)
    finally:
        excel.Quit()
    word = DispatchEx("Word.Application")
    try:
        print("Word", word.Version, flush=True)
        for i, path in enumerate([ROOT / "templates" / "Review.docx", folder / "Review.docx"]):
            doc = word.Documents.Open(str(path), ReadOnly=True, AddToRecentFiles=False)
            try:
                print("Word pages", doc.ComputeStatistics(2), flush=True)
                doc.ExportAsFixedFormat(str(tmp / f"review{i}.pdf"), 17)
            finally:
                doc.Close(False)
    finally:
        word.Quit()
    try:
        GetActiveObject("PowerPoint.Application")
    except Exception:
        pass
    else:
        print("Skip existing PowerPoint session")
        return
    ppt = DispatchEx("PowerPoint.Application")
    try:
        print("PowerPoint", ppt.Version, flush=True)
        deck = ppt.Presentations.Open(str(folder / "Concept.pptx"), ReadOnly=True, WithWindow=False)
        try:
            assert deck.Slides.Count == 3
            deck.Slides(1).Export(str(tmp / "slide.png"), "PNG", 960, 540)
        finally:
            deck.Close()
    finally:
        if ppt.Presentations.Count == 0:
            ppt.Quit()
    print("Office round-trip passed")


if __name__ == "__main__":
    run()
