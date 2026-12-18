from config import ROOT
from .workbook import workbook
from .reports import report


def templates(folder):
    folder.mkdir(exist_ok=True)
    workbook(folder / "BOQ.xlsx")
    report(folder / "Review.docx")


if __name__ == "__main__":
    templates(ROOT / "templates")
