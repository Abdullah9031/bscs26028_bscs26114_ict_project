import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether

D = json.load(open("/tmp/results.json"))
OLD, SMART = "#c0392b", "#1e8449"

# ---------- chart ----------
fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))
names = [d["name"] for d in D]
for ax, key, title in zip(axes, ["mw", "st", "aAvg"],
                          ["Main-road wait per car (s)", "Stops per car", "Ambulance delay (s)"]):
    x = range(len(D))
    o = [d[key][0] for d in D]; s = [d[key][1] for d in D]
    ax.bar([i - .2 for i in x], o, .4, color=OLD, label="Old fixed timers")
    ax.bar([i + .2 for i in x], s, .4, color=SMART, label="Smart system")
    for i in x:
        ax.text(i - .2, o[i], f"{o[i]:.1f}" if key != "st" else f"{o[i]:.2f}", ha="center", va="bottom", fontsize=8)
        ax.text(i + .2, s[i], f"{s[i]:.1f}" if key != "st" else f"{s[i]:.2f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(list(x)); ax.set_xticklabels(names, fontsize=9)
    ax.set_title(title, fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_ylim(0, max(o) * 1.18)
axes[0].legend(fontsize=8, frameon=False)
fig.tight_layout()
fig.savefig("/tmp/chart.png", dpi=200)

# ---------- pdf ----------
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=22, leading=26, alignment=0, spaceAfter=2)
SUB = ParagraphStyle("SUB", parent=ss["Normal"], fontSize=10, textColor=colors.HexColor("#555555"), spaceAfter=10)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=13, spaceBefore=12, spaceAfter=4)
B = ParagraphStyle("B", parent=ss["Normal"], fontSize=10, leading=14)
SM = ParagraphStyle("SM", parent=B, fontSize=8.5, leading=11.5, textColor=colors.HexColor("#444444"))
CELL = ParagraphStyle("CELL", parent=B, fontSize=9, leading=11)

def pct(o, s): return f"{(o - s) / o * 100:.0f}%" if o > 0 else "-"

rows = [["Traffic level", "Measure", "Old timers", "Smart", "Improvement"]]
spans = []
measures = [("Main-road wait per car (s)", "mw", 1), ("Stops per car on main road", "st", 2),
            ("Side-street wait per car (s)", "sw", 1), ("Ambulance delay (s)", "aAvg", 1)]
for d in D:
    start = len(rows)
    for j, (lab, k, dec) in enumerate(measures):
        first = Paragraph(f"<b>{d['name']}</b><br/>{d['main']:g} cars/min main road each way, {d['side']:g} per side lane<br/>Smart won {d['wins']} of 20 runs", CELL) if j == 0 else ""
        rows.append([first, lab, f"{d[k][0]:.{dec}f}", f"{d[k][1]:.{dec}f}", pct(d[k][0], d[k][1])])
    spans.append((start, len(rows) - 1))

tbl = Table(rows, colWidths=[2.0*inch, 2.0*inch, 0.8*inch, 0.75*inch, 1.0*inch], repeatRows=1)
st = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2d3d")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
      ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
      ("ALIGN", (2, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
      ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#cccccc")),
      ("TEXTCOLOR", (4, 1), (4, -1), colors.HexColor("#1e8449")), ("FONTNAME", (4, 1), (4, -1), "Helvetica-Bold"),
      ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
for a, b in spans:
    st += [("SPAN", (0, a), (0, b)), ("LINEBELOW", (0, b), (-1, b), 0.8, colors.HexColor("#1f2d3d"))]
tbl.setStyle(TableStyle(st))

story = [
    Paragraph("Smart Traffic Lights: Test Results", H1),
    Paragraph("One main road with two intersections, simulation results | December 14, 2026", SUB),
    Paragraph("Summary", H2),
    Paragraph(
        "A rule-based smart signal system (no AI) was compared with old fixed-timer signals on identical simulated traffic. "
        "The smart system keeps the main road green, gives side streets green when cars are waiting or have waited too long, "
        "and clears a path for ambulances. At every traffic level it cut average main-road waiting by roughly 76% to 81% and "
        "it won in all 20 test runs. Even its worst run (4.6, 8.5 and 13.2 s) was better than the best run of the old timers "
        "(21.1, 30.8 and 40.6 s). Ambulances passed both lights with no delay, compared with 27 to 52 seconds under fixed timers.", B),
    Paragraph("Results (average of 20 one-hour runs per traffic level)", H2),
    tbl,
    Spacer(1, 10),
    KeepTogether([Image("/tmp/chart.png", width=7.0*inch, height=7.0*inch*3.2/10)]),
    KeepTogether([Paragraph("How the test was run", H2), Paragraph(
        "Each traffic level used 20 different random traffic patterns, each simulating one hour at one-second steps. "
        "Both systems saw exactly the same cars in every run. An ambulance was sent every 5 minutes, alternating direction "
        "(about 11 completed ambulance runs per hour). Cars are released at one per 2 seconds per lane, and every green-to-green "
        "change includes a 3 second yellow.", B)]),
    Paragraph("The two systems", H2),
    Paragraph(
        "<b>Old fixed timers:</b> a 60 second cycle (33 s main green, 21 s side green, 3 s yellow after each), the two lights not coordinated, "
        "no sensing and no ambulance priority.<br/>"
        "<b>Smart system:</b> main road stays green by default. Side streets get green when cars are waiting and the main road has cleared, "
        "or when a side car has waited over 40 seconds. Side green ends when the side queue empties (maximum 20 s). "
        "An ambulance is detected 12 seconds before a light: a side green is cut short, the yellow still runs, then the main road turns green "
        "and holds until the ambulance has passed.", B),
    Paragraph("Safety checks on the simulation", H2),
    Paragraph(
        "Automated checks over many runs confirmed that main and side streets are never green at the same time, "
        "there is always a yellow between greens, and every yellow lasts exactly 3 seconds.", B),
    Paragraph("Limitations (please read)", H2),
    Paragraph(
        "These are results for a simplified model, not a forecast for a real road. The model assumes perfect and instant detection of cars and ambulances, "
        "one lane per direction, no turning vehicles, no pedestrians and no sensor failures. "
        "The ambulance delay of 0 seconds depends on the 12 second advance warning; later detection would give some delay. "
        "Side-street waiting improved much less in rush hour (about 5%) because the smart system favors the main road. "
        "Main-road waits count completed trips only, so in rush hour the old timers, which operate near their capacity, are likely worse than shown. "
        "Real deployment would also need hardware conflict monitoring, fallback to fixed timers if sensors fail, and approval from the road authority.", SM),
]
doc = SimpleDocTemplate("/mnt/user-data/outputs/traffic_results.pdf", pagesize=letter,
                        leftMargin=0.7*inch, rightMargin=0.7*inch, topMargin=0.7*inch, bottomMargin=0.7*inch,
                        title="Smart Traffic Lights: Test Results", author="Traffic simulation project")
doc.build(story)
print("ok")
