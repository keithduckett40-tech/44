"""Builds construction-estimate.xlsx: an estimating workbook with a cost database,
an estimate sheet with live formulas, markup/overhead/tax, and a client-facing quote tab.
Paired with Estimate.gs (Google Sheets automation) for one-click PDF quotes."""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

wb = Workbook()
H = Font(bold=True, color="FFFFFF")
F = PatternFill("solid", fgColor="7F3F00")
IN = PatternFill("solid", fgColor="FFF2CC")
thin = Side(style="thin", color="D9D9D9")
B = Border(top=thin, bottom=thin, left=thin, right=thin)
money = '"$"#,##0.00'


def header(ws, cols, row=1):
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row, i, c)
        cell.font, cell.fill, cell.alignment = H, F, Alignment(horizontal="center", wrap_text=True)


# Cost database
db = wb.active
db.title = "Cost DB"
header(db, ["Code", "Item", "Trade", "Unit", "Material $/unit", "Labor hrs/unit"])
items = [
    ("CON-01", "Concrete slab 4in", "Concrete", "sq ft", 6.50, 0.08),
    ("CON-02", "Footing 12x24", "Concrete", "lin ft", 18.00, 0.35),
    ("FRM-01", "Wall framing 2x4 @16in", "Framing", "sq ft", 3.20, 0.06),
    ("FRM-02", "Roof framing trusses", "Framing", "sq ft", 4.75, 0.05),
    ("DRY-01", "Drywall 1/2in hung + finished", "Drywall", "sq ft", 1.10, 0.035),
    ("ROF-01", "Asphalt shingles arch.", "Roofing", "square", 135.00, 2.5),
    ("ELE-01", "Outlet / switch", "Electrical", "each", 12.00, 0.75),
    ("PLM-01", "Fixture rough-in", "Plumbing", "each", 85.00, 3.0),
    ("PNT-01", "Interior paint 2 coats", "Painting", "sq ft", 0.45, 0.012),
    ("FLR-01", "LVP flooring", "Flooring", "sq ft", 3.25, 0.04),
]
for r, it in enumerate(items, 2):
    for c, v in enumerate(it, 1):
        db.cell(r, c, v)
    db.cell(r, 5).number_format = money
for col, w in zip("ABCDEF", (10, 32, 12, 9, 15, 15)):
    db.column_dimensions[col].width = w

# Settings
st = wb.create_sheet("Settings")
settings = [("Labor rate ($/hr)", 65), ("Waste factor", 0.10), ("Overhead", 0.12), ("Profit", 0.10), ("Sales tax on materials", 0.0825), ("Company", "Your Company LLC"), ("Client", "Client name"), ("Project", "Garage addition, 24x24")]
for r, (k, v) in enumerate(settings, 1):
    st.cell(r, 1, k).font = Font(bold=True)
    c = st.cell(r, 2, v)
    c.fill = IN
    if isinstance(v, float) and v < 1:
        c.number_format = "0.0%"
st.column_dimensions["A"].width, st.column_dimensions["B"].width = 26, 26

# Estimate
es = wb.create_sheet("Estimate")
header(es, ["Code", "Item", "Unit", "Qty", "Material $/unit", "Labor hrs/unit", "Material total", "Labor total", "Line total"])
dv = DataValidation(type="list", formula1="='Cost DB'!$A$2:$A$200", allow_blank=True)
es.add_data_validation(dv)
sample = [("CON-01", 576), ("CON-02", 96), ("FRM-01", 768), ("FRM-02", 650), ("ROF-01", 7), ("DRY-01", 1100), ("ELE-01", 12), ("PNT-01", 1100)]
for r in range(2, 42):
    dv.add(f"A{r}")
    if r - 2 < len(sample):
        es.cell(r, 1, sample[r - 2][0]).fill = IN
        es.cell(r, 4, sample[r - 2][1]).fill = IN
    look = lambda col: f"IFERROR(INDEX('Cost DB'!${col}$2:${col}$200,MATCH($A{r},'Cost DB'!$A$2:$A$200,0)),\"\")"
    es.cell(r, 2, f"=IF(A{r}=\"\",\"\",{look('B')})")
    es.cell(r, 3, f"=IF(A{r}=\"\",\"\",{look('D')})")
    es.cell(r, 5, f"=IF(A{r}=\"\",\"\",{look('E')})").number_format = money
    es.cell(r, 6, f"=IF(A{r}=\"\",\"\",{look('F')})")
    es.cell(r, 7, f"=IF(A{r}=\"\",0,D{r}*E{r}*(1+Settings!$B$2))").number_format = money
    es.cell(r, 8, f"=IF(A{r}=\"\",0,D{r}*F{r}*Settings!$B$1)").number_format = money
    es.cell(r, 9, f"=G{r}+H{r}").number_format = money
summary = [("Materials (incl. waste)", "=SUM(G2:G41)"), ("Sales tax on materials", "=I44*Settings!B5"), ("Labor", "=SUM(H2:H41)"),
           ("Direct cost", "=I44+I45+I46"), ("Overhead", "=I47*Settings!B3"), ("Profit", "=(I47+I48)*Settings!B4"), ("TOTAL BID", "=I47+I48+I49")]
for i, (k, f) in enumerate(summary, 44):
    es.cell(i, 8, k).font = Font(bold=True)
    c = es.cell(i, 9, f)
    c.number_format, c.font = money, Font(bold=(k == "TOTAL BID"))
for col, w in zip("ABCDEFGHI", (10, 30, 8, 9, 14, 13, 15, 14, 15)):
    es.column_dimensions[col].width = w
es.freeze_panes = "A2"

# Client quote (no internal costs shown)
q = wb.create_sheet("Quote")
q["A1"] = "=Settings!B6"
q["A1"].font = Font(bold=True, size=16)
q["A3"], q["B3"] = "Prepared for:", "=Settings!B7"
q["A4"], q["B4"] = "Project:", "=Settings!B8"
q["A5"], q["B5"] = "Date:", "=TODAY()"
q["B5"].number_format = "mmmm d, yyyy"
header(q, ["Scope item", "Quantity", "Unit"], row=7)
for r in range(8, 48):
    s = r - 6
    q.cell(r, 1, f"=IF(Estimate!A{s}=\"\",\"\",Estimate!B{s})")
    q.cell(r, 2, f"=IF(Estimate!A{s}=\"\",\"\",Estimate!D{s})")
    q.cell(r, 3, f"=IF(Estimate!A{s}=\"\",\"\",Estimate!C{s})")
q["A49"], q["C49"] = "Total price", "=Estimate!I50"
q["A49"].font = q["C49"].font = Font(bold=True, size=13)
q["C49"].number_format = money
q["A51"] = "Price valid for 30 days. 50% deposit to schedule, balance on completion."
q.column_dimensions["A"].width, q.column_dimensions["B"].width, q.column_dimensions["C"].width = 40, 12, 16
wb.move_sheet("Estimate", offset=-2)
wb.save("construction-estimate.xlsx")
print("saved construction-estimate.xlsx")
