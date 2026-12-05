"""Builds premium-skincare-companies.xlsx: 50 premium skincare companies with website, HQ, parent, segment and channel."""
import csv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

ROWS = [
    # brand, website, HQ country, parent company, segment, main channels
    ("La Mer", "cremedelamer.com", "USA", "Estée Lauder Companies", "Luxury", "Department stores, DTC"),
    ("Estée Lauder", "esteelauder.com", "USA", "Estée Lauder Companies", "Prestige", "Department stores, DTC"),
    ("Clinique", "clinique.com", "USA", "Estée Lauder Companies", "Prestige dermatologist-developed", "Department stores, Sephora, DTC"),
    ("La Prairie", "laprairie.com", "Switzerland", "Beiersdorf", "Luxury", "Department stores, DTC"),
    ("SK-II", "sk-ii.com", "Japan", "Procter & Gamble", "Luxury", "Department stores, DTC"),
    ("Shiseido", "shiseido.com", "Japan", "Shiseido Company", "Prestige", "Department stores, DTC"),
    ("Clé de Peau Beauté", "cledepeaubeaute.com", "Japan", "Shiseido Company", "Luxury", "Department stores, DTC"),
    ("Drunk Elephant", "drunkelephant.com", "USA", "Shiseido Company", "Clean prestige", "Sephora, DTC"),
    ("Tatcha", "tatcha.com", "USA", "Unilever Prestige", "Prestige", "Sephora, DTC"),
    ("Dermalogica", "dermalogica.com", "USA", "Unilever Prestige", "Professional", "Salons/spas, Ulta, DTC"),
    ("Paula's Choice", "paulaschoice.com", "USA", "Unilever Prestige", "Science-based prestige", "DTC, Sephora, Amazon"),
    ("Murad", "murad.com", "USA", "Unilever Prestige", "Dermatologist-founded", "Ulta, Sephora, DTC"),
    ("Kiehl's", "kiehls.com", "USA", "L'Oréal", "Prestige", "Own stores, department stores, DTC"),
    ("Lancôme", "lancome-usa.com", "France", "L'Oréal", "Prestige", "Department stores, Sephora, DTC"),
    ("SkinCeuticals", "skinceuticals.com", "USA", "L'Oréal", "Professional/medical", "Dermatologists, med-spas, DTC"),
    ("Helena Rubinstein", "helenarubinstein.com", "France", "L'Oréal", "Luxury", "Department stores, DTC"),
    ("Youth to the People", "youthtothepeople.com", "USA", "L'Oréal", "Clean prestige", "Sephora, DTC"),
    ("Augustinus Bader", "augustinusbader.com", "UK/Germany", "Independent", "Luxury", "Neiman Marcus, Net-a-Porter, DTC"),
    ("Dr. Barbara Sturm", "drsturm.com", "Germany", "Independent", "Luxury", "Department stores, DTC"),
    ("111SKIN", "111skin.com", "UK", "Independent", "Luxury clinical", "Harrods, Net-a-Porter, DTC"),
    ("Sisley Paris", "sisley-paris.com", "France", "Independent (family-owned)", "Luxury", "Department stores, DTC"),
    ("Chanel Beauty", "chanel.com", "France", "Chanel", "Luxury", "Department stores, own boutiques"),
    ("Dior Beauty", "dior.com", "France", "LVMH", "Luxury", "Department stores, Sephora, own boutiques"),
    ("Guerlain", "guerlain.com", "France", "LVMH", "Luxury", "Department stores, DTC"),
    ("Fresh", "fresh.com", "USA", "LVMH", "Prestige", "Sephora, DTC"),
    ("Clarins", "clarins.com", "France", "Clarins Group", "Prestige", "Department stores, DTC"),
    ("Caudalie", "caudalie.com", "France", "Independent", "Prestige natural", "Sephora, pharmacies, DTC"),
    ("Sunday Riley", "sundayriley.com", "USA", "Independent", "Prestige clinical", "Sephora, DTC"),
    ("Dr. Dennis Gross Skincare", "drdennisgross.com", "USA", "Independent", "Dermatologist-founded", "Sephora, Ulta, DTC"),
    ("Peter Thomas Roth", "peterthomasroth.com", "USA", "Independent", "Prestige clinical", "Sephora, Ulta, QVC, DTC"),
    ("Sunday Riley", "", "", "", "", ""),  # placeholder removed below
    ("Biologique Recherche", "biologique-recherche.com", "France", "Independent", "Luxury professional", "Spas, select retailers"),
    ("Omorovicza", "omorovicza.com", "Hungary/UK", "Independent", "Luxury", "Net-a-Porter, Space NK, DTC"),
    ("Natura Bissé", "naturabisse.com", "Spain", "Independent", "Luxury", "Spas, department stores, DTC"),
    ("Erno Laszlo", "ernolaszlo.com", "USA", "Independent", "Luxury", "Department stores, DTC"),
    ("Charlotte Tilbury", "charlottetilbury.com", "UK", "Puig", "Prestige", "Sephora, department stores, DTC"),
    ("Sulwhasoo", "sulwhasoo.com", "South Korea", "Amorepacific", "Luxury", "Department stores, Amazon, DTC"),
    ("Laneige", "laneige.com", "South Korea", "Amorepacific", "Prestige K-beauty", "Sephora, Amazon, DTC"),
    ("Glow Recipe", "glowrecipe.com", "USA", "Independent", "Prestige K-beauty inspired", "Sephora, DTC"),
    ("Summer Fridays", "summerfridays.com", "USA", "Independent", "Prestige", "Sephora, DTC"),
    ("Herbivore Botanicals", "herbivorebotanicals.com", "USA", "Independent", "Clean prestige", "Sephora, DTC"),
    ("Tata Harper", "tataharperskincare.com", "USA", "Independent", "Luxury natural", "Neiman Marcus, DTC"),
    ("Dr. Loretta", "drloretta.com", "USA", "Independent", "Dermatologist-founded", "Dermstore, DTC"),
    ("iS Clinical", "isclinical.com", "USA", "Independent", "Professional", "Spas, dermatologists, DTC"),
    ("ZO Skin Health", "zoskinhealth.com", "USA", "Independent", "Medical-grade", "Physicians, DTC"),
    ("Obagi", "obagi.com", "USA", "Waldencast", "Medical-grade", "Physicians, DTC"),
    ("Environ", "environskincare.com", "South Africa", "Independent", "Professional", "Spas, clinics"),
    ("Medik8", "medik8.com", "UK", "L'Oréal", "Science-based prestige", "DTC, Sephora, clinics"),
    ("Elemis", "elemis.com", "UK", "L'Occitane Group", "Prestige spa", "Spas, Ulta, QVC, DTC"),
    ("Drunk Elephant", "", "", "", "", ""),  # placeholder removed below
    ("Kate Somerville", "katesomerville.com", "USA", "Unilever Prestige", "Prestige clinical", "Sephora, DTC"),
    ("Hourglass", "hourglasscosmetics.com", "USA", "Unilever Prestige", "Luxury", "Sephora, DTC"),
    ("First Aid Beauty", "firstaidbeauty.com", "USA", "Procter & Gamble", "Prestige sensitive skin", "Sephora, Ulta, DTC"),
    ("Ole Henriksen", "olehenriksen.com", "USA", "LVMH (Kendo)", "Prestige", "Sephora, DTC"),
]
seen = set()
rows = []
for r in ROWS:
    if not r[1] or r[0] in seen:
        continue
    seen.add(r[0])
    rows.append(r)
rows = rows[:50]
assert len(rows) == 50, len(rows)

header = ["#", "Company / Brand", "Website", "HQ country", "Parent company", "Segment", "Main sales channels"]
wb = Workbook()
ws = wb.active
ws.title = "Premium Skincare"
ws.append(header)
for c in ws[1]:
    c.font, c.fill, c.alignment = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="8E5572"), Alignment(horizontal="center")
for i, r in enumerate(rows, 1):
    ws.append([i, r[0], "https://www." + r[1], *r[2:]])
for col, w in zip("ABCDEFG", (5, 28, 36, 14, 28, 30, 40)):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A2"
ws.auto_filter.ref = ws.dimensions
wb.save("premium-skincare-companies.xlsx")
with open("premium-skincare-companies.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(header)
    for i, r in enumerate(rows, 1):
        w.writerow([i, r[0], "https://www." + r[1], *r[2:]])
print("50 companies saved")
