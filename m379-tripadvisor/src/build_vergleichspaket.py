"""Baut das Vergleichspaket für B.41.A (Ergebnistabellen als Excel + Notebook als HTML).

Aufruf:  python src/build_vergleichspaket.py
Ergebnis: vergleich_b41a/Vergleichsgrundlage_dina/ und Vergleichsgrundlage_dina.zip
"""
import os, shutil, subprocess, warnings, zipfile
warnings.filterwarnings("ignore")
import pandas as pd
import analysis as A
from codebook import LABEL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "vergleich_b41a", "Vergleichsgrundlage_dina")
os.makedirs(OUT, exist_ok=True)

df = A.load()
n = len(df)
unz = df[df.overall <= 2]
d1 = pd.read_csv(os.path.join(ROOT, "output", "entscheid1_themen.csv"))
d2 = pd.read_csv(os.path.join(ROOT, "output", "entscheid2_regression.csv"))
d3 = pd.read_csv(os.path.join(ROOT, "output", "entscheid3_ki_pruefung.csv"))
_, r2 = A.decision2(df)
stab = next(x for x in A.decision3(df) if isinstance(x, dict))
stars = A.complaint_by_stars(df)
topics = d3[d3.thema != "complaint"]
c = d3[d3.thema == "complaint"].iloc[0]
complaint_share = (df.complaint >= 0.5).mean()

uebersicht = pd.DataFrame([
    ("Datenbasis", "Bewertungen (die ersten 5'000)", n),
    ("Datenbasis", "davon unzufrieden (1–2 Sterne)", len(unz)),
    ("Datenbasis", "KI-Modell", "Jev (jev-1.14.0), Schwelle 0.5"),
    ("Datenbasis", "Anzahl Themen im Codebuch", len(topics)),
    ("E1", "Anteil Bewertungen mit Beschwerde (alle)", round(complaint_share, 3)),
    ("E1", "Top-Thema bei Unzufriedenen", f"{d1.Thema[0]} ({d1.anteil_unzufrieden[0]:.1%})"),
    ("E1", "2. Thema", f"{d1.Thema[1]} ({d1.anteil_unzufrieden[1]:.1%})"),
    ("E1", "3. Thema", f"{d1.Thema[2]} ({d1.anteil_unzufrieden[2]:.1%})"),
    ("E2", "R² Gesamtnote ~ 5 Teilnoten", round(r2["r2_a"], 3)),
    ("E2", "R² Gesamtnote ~ 5 Teilnoten + Themen", round(r2["r2_b"], 3)),
    ("E2", "grösster Sterne-Abzug ohne eigene Teilnote", "Personal & Service (−0.38 Sterne)"),
    ("E3", "Beschwerde erkennen: F1 Jev", round(c.jev_f1, 2)),
    ("E3", "Beschwerde erkennen: F1 Stichwortsuche", round(c.kw_f1, 2)),
    ("E3", "Themen zuordnen: Makro-F1 Jev", round(topics.jev_f1.mean(), 2)),
    ("E3", "Themen zuordnen: Makro-F1 Stichwortsuche", round(topics.kw_f1.mean(), 2)),
    ("E3", "schwächstes Thema (F1)", f"{topics.sort_values('jev_f1').Thema.iloc[0]} ({topics.jev_f1.min():.2f})"),
    ("E3", "Stabilität: gekippte Entscheide bei 2. Durchlauf", f"{stab['gekippt']} von {stab['entscheide']}"),
    ("E3", "Referenz", "100 Bewertungen, KI-gestützt codiert"),
], columns=["Entscheid", "Kennzahl", "Wert"])

e1 = d1.rename(columns={"thema": "code", "anteil_unzufrieden": "Anteil Unzufriedene",
                        "von": "KI 95% unten", "bis": "KI 95% oben", "anzahl": "Anzahl",
                        "n": "n Unzufriedene", "anteil_zufrieden": "Anteil Zufriedene (4–5)",
                        "faktor": "Faktor unzufrieden/zufrieden"})

# Meine Themen auf Darios 13 Kategorien umgerechnet
mapping = {
    "Personal": ["staff_service"], "Zimmer": ["room_condition", "room_size"],
    "Sauberkeit": ["cleanliness", "pests"], "Haustechnik": ["ac_heating", "bathroom_plumbing"],
    "Preis": ["price_value"], "Schlaf / Lärm": ["noise", "bed_comfort"],
    "Check-in / Reservation": ["checkin_booking"], "Essen & Getränke": ["food_breakfast"],
    "Lage": ["location_safety"], "Parkplatz": ["parking"], "WLAN": ["wifi"],
}
dario = {"Personal": 66.3, "Zimmer": 66.5, "Sauberkeit": 53.5, "Haustechnik": 44.9, "Preis": 45.7,
         "Schlaf / Lärm": 42.7, "Check-in / Reservation": 25.6, "Essen & Getränke": 27.6,
         "Lage": 18.1, "Parkplatz": 13.0, "WLAN": 9.2}
rows = []
for k, cols in mapping.items():
    mine = (unz[cols] >= 0.5).any(axis=1).mean() * 100
    rows.append((k, " + ".join(LABEL[x] for x in cols), round(mine, 1), dario[k], round(mine - dario[k], 1)))
vgl = pd.DataFrame(rows, columns=["Kategorie (wie Dario)", "meine Themen", "ich %", "Dario %", "Differenz Pp."])

e2 = d2.rename(columns={"thema": "code", "abgefragt": "hat eigene Teilnote", "sterne_effekt": "Sterne-Effekt",
                        "von": "KI 95% unten", "bis": "KI 95% oben", "p_wert": "p-Wert",
                        "anteil_alle": "Anteil alle Bewertungen"})
e3 = d3.rename(columns={"thema": "code", "ref_ja": "Referenz ja", "jev_genauigkeit": "Jev Genauigkeit",
                        "jev_praezision": "Jev Präzision", "jev_trefferquote": "Jev Trefferquote",
                        "jev_f1": "Jev F1", "kw_praezision": "Stichwort Präzision",
                        "kw_trefferquote": "Stichwort Trefferquote", "kw_f1": "Stichwort F1",
                        "unsicher": "Anteil unsicher (0.3–0.7)"})
st = stars.reset_index().rename(columns={"overall": "Sterne", "anteil_beschwerde": "Anteil mit Beschwerde",
                                         "anteil_unsicher": "Anteil unsicher"})
jev = pd.read_csv(os.path.join(ROOT, "data", "jev_results.csv"))
jev = jev.merge(df[["review_id", "overall"]], on="review_id").sort_values("review_id")

xlsx = os.path.join(OUT, "Ergebnistabellen_dina.xlsx")
with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
    for name, t in [("Übersicht", uebersicht), ("E1 Themen", e1), ("E1 Vergleich Dario", vgl),
                    ("E1 Beschwerde nach Sternen", st), ("E2 Sterne-Effekt", e2),
                    ("E3 KI-Prüfung", e3), ("Jev pro Bewertung", jev)]:
        t.round(4).to_excel(w, sheet_name=name, index=False)
        ws = w.sheets[name]
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(45, max(10, max(len(str(x.value or "")) for x in col[:60]) + 2))
        ws.freeze_panes = "A2"

# Notebook (mit allen Ausgaben) als HTML, damit man es ohne Python/API-Key ansehen kann
nb = os.path.join(ROOT, "notebook", "M379_Tripadvisor_Standalone.ipynb")
subprocess.run(["jupyter", "nbconvert", "--to", "html", nb, "--output-dir", OUT,
                "--output", "Auswertung_dina"], check=True, capture_output=True)
shutil.copy(nb, os.path.join(OUT, "Auswertung_dina.ipynb"))
for i, f in enumerate(["grafik1_themen_unzufriedene", "grafik2_teilnoten_luecken", "grafik3_ki_zuverlaessigkeit"], 1):
    shutil.copy(os.path.join(ROOT, "output", f + ".png"), os.path.join(OUT, f"Grafik_E{i}_dina.png"))
shutil.copy(os.path.join(ROOT, "vergleich_b41a", "B41A_Vergleich_Tripadvisor.pdf"), OUT)
for md, name in [("02_Management_Summary.md", "Management_Summary_dina.docx"), ("01_Konzept.md", "Konzept_Codebuch_dina.docx")]:
    subprocess.run(["pandoc", os.path.join(ROOT, md), "-o", os.path.join(OUT, name),
                    "--resource-path", ROOT], check=True, cwd=ROOT)

z = OUT + ".zip"
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
    for f in sorted(os.listdir(OUT)):
        zf.write(os.path.join(OUT, f), os.path.join("Vergleichsgrundlage_dina", f))
print(vgl.to_string(index=False)); print(uebersicht.to_string(index=False)); print(z)
