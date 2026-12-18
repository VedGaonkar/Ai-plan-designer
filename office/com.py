"""Open only generated files, read-only. Never save over user work."""


def review(folder, confirmed=False):
    if confirmed is not True:
        raise PermissionError("Confirm opening output in Office")
    from win32com.client import Dispatch

    excel = Dispatch("Excel.Application")
    book = excel.Workbooks.Open(str(folder / "BOQ.xlsx"), UpdateLinks=0, ReadOnly=True)
    book.Worksheets("Summary").Calculate()
    excel.Visible = True
    word = Dispatch("Word.Application")
    word.Documents.Open(str(folder / "Review.docx"), ReadOnly=True, AddToRecentFiles=False)
    word.Visible = True
    ppt = Dispatch("PowerPoint.Application")
    ppt.Presentations.Open(str(folder / "Concept.pptx"), ReadOnly=True, WithWindow=True)
    return [str(a.Version) for a in (excel, word, ppt)]
