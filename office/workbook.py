from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation
from datetime import date
from quantity_estimation.engine import estimate


def workbook(path, plan=None, measurements=None, rates=None):
    rows = estimate(plan, measurements, rates)
    wb = Workbook()
    wb.remove(wb.active)

    def sheet(name, title, subtitle, headers, widths):
        s = wb.create_sheet(name)
        s.sheet_view.showGridLines = False
        s.freeze_panes = "C6"
        for i, width in enumerate(widths, 1):
            s.column_dimensions[col(i)].width = width
        for i, txt in [(2, title), (3, subtitle)]:
            s.merge_cells(start_row=i, end_row=i, start_column=1, end_column=len(headers))
            s.cell(i, 1, txt)
            s.row_dimensions[i].height = 26
        for j, h in enumerate(headers, 1):
            s.cell(5, j, h)
        s.row_dimensions[5].height = 28
        s.sheet_properties.pageSetUpPr.fitToPage = True
        s.page_setup.orientation = "landscape"
        s.page_setup.fitToWidth = 1
        return s

    summary = sheet(
        "Summary",
        "Concept cost review",
        "All rates must use one currency. Excludes tax, overhead and contingency.",
        ["Work item", "Material cost", "Labour hours", "Labour cost", "Direct cost", "Status"],
        [23, 18, 17, 18, 18, 22],
    )
    take = sheet(
        "Takeoff",
        "Quantity take-off",
        "Use metres and kg. Enter a verified net quantity in blue. Zero means excluded.",
        ["Work item", "Unit", "Measurement basis", "Quantity"],
        [24, 14, 40, 20],
    )
    rate = sheet(
        "Rates",
        "Local rate analysis",
        "Enter material per unit, labour hours per unit, hourly wage and evidence. Enter 0 for verified zero components.",
        [
            "Work item",
            "Unit",
            "Material / unit",
            "Hours / unit",
            "Wage / hour",
            "Source",
            "Location",
            "Quote date",
            "Direct rate",
        ],
        [22, 10, 18, 16, 16, 30, 23, 18, 17],
    )
    boq = sheet(
        "BOQ",
        "Bill of quantities",
        "An amount appears only when the quantity, component rates and source details are complete.",
        ["Work item", "Unit", "Quantity", "Unit rate", "Amount"],
        [25, 13, 20, 20, 24],
    )
    for i, item in enumerate(rows, 6):
        name = item["name"]
        unit = item["unit"]
        r = item["rate"] or {}
        take.append([name, unit, item["basis"], item["quantity"]])
        rate.append(
            [
                name,
                unit,
                *[r.get(k) for k in ("material", "hours", "wage", "source", "location")],
                date.fromisoformat(r["date"]) if r else None,
                f'=IF(AND(COUNT(C{i}:E{i})=3,MIN(C{i}:E{i})>=0,LEN(TRIM(F{i}))>0,LEN(TRIM(G{i}))>0,ISNUMBER(H{i}),H{i}>0),C{i}+D{i}*E{i},"")',
            ]
        )
        boq.append(
            [
                name,
                unit,
                f'=IF(AND(ISNUMBER(Takeoff!D{i}),Takeoff!D{i}>=0),Takeoff!D{i},"")',
                f"=Rates!I{i}",
                f'=IF(COUNT(C{i}:D{i})=2,C{i}*D{i},"")',
            ]
        )
        summary.append(
            [
                name,
                f'=IF(ISNUMBER(E{i}),BOQ!C{i}*Rates!C{i},"")',
                f'=IF(ISNUMBER(E{i}),BOQ!C{i}*Rates!D{i},"")',
                f'=IF(ISNUMBER(E{i}),C{i}*Rates!E{i},"")',
                f"=BOQ!E{i}",
                f'=IF(ISNUMBER(E{i}),"Priced",IF(ISNUMBER(BOQ!C{i}),"Rate missing","Quantity missing"))',
            ]
        )
    end = 5 + len(rows)
    summary.append(
        [
            "Total",
            *[f'=IF(COUNT({c}6:{c}{end})={len(rows)},SUM({c}6:{c}{end}),"")' for c in "BCDE"],
            f'=IF(ISNUMBER(E{end+1}),"Complete","Incomplete")',
        ]
    )
    for s, area in [(take, f"D6:D{end}"), (rate, f"C6:E{end}")]:
        dv = DataValidation(
            type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True
        )
        dv.showErrorMessage = True
        dv.error = "Enter a nonnegative number"
        s.add_data_validation(dv)
        dv.add(area)
    for s in wb:
        for row in s.iter_rows():
            for c in row:
                i = c.row
                j = c.column
                editable = i >= 6 and ((s == rate and 3 <= j <= 8) or (s == take and j == 4))
                total = s == summary and i == end + 1
                c.font = Font(
                    name="Calibri",
                    size=15 if i == 2 else 11,
                    bold=i in (2, 5) or total,
                    color="FFFFFF" if i == 5 else "1254BC" if editable else "163542",
                )
                c.fill = PatternFill(
                    "solid",
                    fgColor=(
                        "193D4C"
                        if i == 5
                        else (
                            "CAECE3"
                            if total
                            else "E6F1FF" if editable else "F3F7F8" if i % 2 == 0 else "FFFFFF"
                        )
                    ),
                )
                c.alignment = Alignment(vertical="center", wrap_text=True)
                if i >= 6:
                    s.row_dimensions[i].height = 32
                    c.number_format = "yyyy-mm-dd" if s == rate and j == 8 else "#,##0.000"
    with path.open("xb") as stream:
        wb.save(stream)
    return path
