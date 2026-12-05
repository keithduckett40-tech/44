"""Builds date-calculator.xlsx: add or subtract any number of days (calendar or business days) from a date."""
from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

wb = Workbook()
ws = wb.active
ws.title = "Calculator"
head = Font(bold=True, color="FFFFFF")
fill = PatternFill("solid", fgColor="2F5597")
inp = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="BFBFBF")
box = Border(left=thin, right=thin, top=thin, bottom=thin)

ws["A1"] = "Date Calculator"
ws["A1"].font = Font(bold=True, size=16)
ws["A2"] = "Yellow cells are inputs. Use a negative number to go back in time."

rows = [
    ("Start date", date(2026, 12, 5), "input"),
    ("Days to add (negative = subtract)", 45, "input"),
    ("Count", "Calendar days", "input"),
    ("Result date", '=IF(B6="Business days",WORKDAY(B4,B5,Holidays!A2:A50),B4+B5)', "out"),
    ("Day of week", '=TEXT(B7,"dddd")', "out"),
    ("Calendar days between", "=B7-B4", "out"),
    ("Business days between", '=NETWORKDAYS(MIN(B4,B7),MAX(B4,B7),Holidays!A2:A50)-1', "out"),
]
for i, (label, value, kind) in enumerate(rows, start=4):
    ws.cell(i, 1, label).font = Font(bold=True)
    c = ws.cell(i, 2, value)
    c.border = box
    if kind == "input":
        c.fill = inp
for r in (4, 7):
    ws.cell(r, 2).number_format = "mmm d, yyyy"
dv = DataValidation(type="list", formula1='"Calendar days,Business days"', allow_blank=False)
ws.add_data_validation(dv)
dv.add("B6")

# Batch sheet: many dates at once
b = wb.create_sheet("Batch")
for col, h in enumerate(["Start date", "Days (+/-)", "Business days? (Y/N)", "Result", "Weekday"], start=1):
    c = b.cell(1, col, h)
    c.font, c.fill, c.alignment = head, fill, Alignment(horizontal="center")
samples = [(date(2026, 1, 15), 30, "N"), (date(2026, 3, 1), -10, "N"), (date(2026, 7, 2), 5, "Y"), (date(2026, 12, 24), 3, "Y"), (date(2027, 2, 27), 1, "N")]
for r, (d, n, bd) in enumerate(samples, start=2):
    b.cell(r, 1, d).number_format = "yyyy-mm-dd"
    b.cell(r, 2, n)
    b.cell(r, 3, bd)
for r in range(2, 202):
    b.cell(r, 4, f'=IF(A{r}="","",IF(UPPER(C{r})="Y",WORKDAY(A{r},B{r},Holidays!$A$2:$A$50),A{r}+B{r}))').number_format = "yyyy-mm-dd"
    b.cell(r, 5, f'=IF(D{r}="","",TEXT(D{r},"ddd"))')
for col, w in zip("ABCDE", (14, 12, 22, 14, 10)):
    b.column_dimensions[col].width = w

# Holidays used by business-day math
h = wb.create_sheet("Holidays")
h["A1"], h["B1"] = "Date", "Holiday (edit freely)"
for c in (h["A1"], h["B1"]):
    c.font, c.fill = head, fill
us = [(date(2026, 1, 1), "New Year's Day"), (date(2026, 1, 19), "MLK Day"), (date(2026, 2, 16), "Presidents' Day"),
      (date(2026, 5, 25), "Memorial Day"), (date(2026, 6, 19), "Juneteenth"), (date(2026, 7, 3), "Independence Day (observed)"),
      (date(2026, 9, 7), "Labor Day"), (date(2026, 11, 26), "Thanksgiving"), (date(2026, 12, 25), "Christmas"),
      (date(2027, 1, 1), "New Year's Day")]
for r, (d, name) in enumerate(us, start=2):
    h.cell(r, 1, d).number_format = "yyyy-mm-dd"
    h.cell(r, 2, name)
h.column_dimensions["A"].width, h.column_dimensions["B"].width = 14, 30
ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 36, 22
wb.save("date-calculator.xlsx")
print("saved date-calculator.xlsx")
