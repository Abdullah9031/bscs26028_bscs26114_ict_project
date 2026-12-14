import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
                                KeepTogether, PageBreak, Preformatted)

# ---------- diagram ----------
fig, ax = plt.subplots(figsize=(8.2, 4.4)); ax.set_xlim(0, 100); ax.set_ylim(0, 42); ax.axis("off")
def box(x, y, w, h, title, sub, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.5", fc=fc, ec="#1f2d3d", lw=1.4))
    ax.text(x + w/2, y + h*0.66, title, ha="center", va="center", fontsize=11.5, fontweight="bold", color="#1f2d3d")
    ax.text(x + w/2, y + h*0.30, sub, ha="center", va="center", fontsize=8.6, color="#333")
def arrow(x1, y1, x2, y2, c="#1f2d3d"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, lw=1.6, color=c))
box(2, 24, 26, 14, "1. Sensors", "cameras or in-road loops\ncount cars waiting\non every approach", "#d6eaf8")
box(37, 24, 26, 14, "2. Controller", "roadside box runs\nsimple if/else rules\n(no AI)", "#fdebd0")
box(72, 24, 26, 14, "3. Traffic lights", "main road, side street,\n3 s yellow always", "#d5f5e3")
box(2, 2, 26, 14, "Ambulance detection", "siren microphone, GPS\nor radio transmitter\n(about 12 s before the light)", "#fadbd8")
box(37, 2, 26, 14, "Priority override", "cut side green short,\nyellow still runs,\nhold main road green", "#fadbd8")
box(72, 2, 26, 14, "Safety monitor", "never two crossing greens;\nfixed timer fallback\nif a sensor fails", "#e8daef")
arrow(28.5, 31, 36.5, 31); arrow(63.5, 31, 71.5, 31)
arrow(28.5, 9, 36.5, 9, "#c0392b"); arrow(50, 16.5, 50, 23.5, "#c0392b")
arrow(85, 16.5, 85, 23.5, "#6c3483")
fig.tight_layout(); fig.savefig("/tmp/diagram.png", dpi=200)

# ---------- styles ----------
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Title"], fontSize=22, leading=26, alignment=0, spaceAfter=2)
SUB = ParagraphStyle("SUB", parent=ss["Normal"], fontSize=10, textColor=colors.HexColor("#555555"), spaceAfter=8)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontSize=14, spaceBefore=12, spaceAfter=4, keepWithNext=1, textColor=colors.HexColor("#1f2d3d"))
H3 = ParagraphStyle("H3", parent=ss["Heading3"], fontSize=11.5, spaceBefore=8, spaceAfter=3, keepWithNext=1)
B = ParagraphStyle("B", parent=ss["Normal"], fontSize=10, leading=14)
SM = ParagraphStyle("SM", parent=B, fontSize=8.8, leading=12, textColor=colors.HexColor("#444444"))
CELL = ParagraphStyle("CELL", parent=B, fontSize=9, leading=12)
BUL = ParagraphStyle("BUL", parent=B, leftIndent=14, bulletIndent=2, spaceAfter=2)
CODE = ParagraphStyle("CODE", fontName="Courier", fontSize=8.8, leading=11.5)

def bullets(items): return [Paragraph(i, BUL, bulletText="\u2022") for i in items]
def steps(items): return [Paragraph(f"<b>{n}.</b> {t}", ParagraphStyle("S", parent=B, leftIndent=18, firstLineIndent=-18, spaceAfter=3)) for n, t in enumerate(items, 1)]
def code(txt):
    t = Table([[Preformatted(txt, CODE)]], colWidths=[6.9*inch])
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#f2f4f6")), ("BOX", (0,0), (-1,-1), 0.5, colors.HexColor("#cfd4d9")),
                           ("LEFTPADDING", (0,0), (-1,-1), 8), ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6)]))
    return t
def table(rows, widths, head=True):
    data = [[Paragraph(str(c), CELL) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    st = [("VALIGN", (0,0), (-1,-1), "TOP"), ("LINEBELOW", (0,0), (-1,-1), 0.25, colors.HexColor("#cccccc")),
          ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)]
    if head: st += [("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1f2d3d"))]
    t.setStyle(TableStyle(st))
    if head:
        for j, c in enumerate(rows[0]): data[0][j] = Paragraph(f"<font color='white'><b>{c}</b></font>", CELL)
        t = Table(data, colWidths=widths, repeatRows=1); t.setStyle(TableStyle(st))
    return t

S = []
S += [Paragraph("Smart Traffic Lights: How It Works and How to Put It on GitHub", H1),
      Paragraph("Project guide | December 14, 2026", SUB)]

# ===== PART 1 =====
S += [Paragraph("Part 1. How the system works", H2),
      Paragraph("The project simulates one main road with two traffic lights (A and B) and compares two ways of running them. "
                "<b>Old fixed timers</b> repeat the same 60 second cycle whatever the traffic does. "
                "The <b>smart system</b> looks at how many cars are waiting and decides what to do. "
                "It is made of plain rules (if this, then that). It is not artificial intelligence and nothing is learned.", B),
      Spacer(1, 6), Image("/tmp/diagram.png", width=6.9*inch, height=6.9*inch*4.4/8.2),
      Paragraph("Figure 1. The parts of a real smart signal and how they connect. The simulation models the controller rules and the signals.", SM),
      Paragraph("The rules the smart system follows", H3),
      table([["Situation", "What the smart system does"],
             ["No side-street cars waiting", "Keep the main road green."],
             ["A side-street car is waiting and the main road has cleared", "Show a 3 second yellow, then give the side street green."],
             ["A side-street car has waited over 40 seconds", "Switch to the side street even if main-road cars are still coming (so nobody waits forever)."],
             ["Side street green and its queue is empty", "End the side green early (never longer than 20 seconds) and return to the main road."],
             ["An ambulance is about 12 seconds away", "Cut a side green short (the yellow still runs), turn the main road green and hold it until the ambulance has passed. The ambulance also moves to the front of its queue."]],
            [2.6*inch, 4.3*inch]),
      Paragraph("Safety built into the design", H3)]
S += bullets(["Every change between greens goes through a 3 second yellow, and the yellow always lasts exactly 3 seconds.",
              "The simulation never shows green to the main road and a side street at the same time (checked automatically over many runs).",
              "In a real installation a separate hardware conflict monitor enforces this, and the lights fall back to ordinary fixed timers if a sensor fails."])
S += [Paragraph("What you see in the app", H3)]
S += bullets(["<b>Side by side view:</b> old fixed timers on the left, smart system on the right, running on the same cars. Blue cars use the main road, orange cars use the side streets, red cars are ambulances.",
              "<b>Bottom bar:</b> a status strip (time, traffic level, speed, priority, ambulance on the road) and buttons for Pause/Play, Speed, Traffic (Light, Normal, Rush hour), Send ambulance east or west, Priority on/off, Follow and Restart.",
              "<b>Follow mode:</b> a third-person camera behind one car driving through both lights in each system at once, with a message such as &quot;Stopped at red light A, waiting 23 s&quot; and a running count of its wait and stops."])
S += [Paragraph("What the tests showed", H3),
      Paragraph("Over 20 random one-hour runs at each traffic level, the smart system cut average main-road waiting by 76% to 81% and won every run. "
                "Ambulances passed both lights with no delay, compared with 27 to 52 seconds on fixed timers. "
                "The full numbers are in the separate Results Report.", B),
      Paragraph("Limits to be honest about", H3)]
S += bullets(["This is a simplified model: one lane each way, perfect and instant detection, no pedestrians, no turning vehicles, no sensor failures.",
              "The 0 second ambulance delay depends on the 12 second advance warning.",
              "Side streets improve much less in rush hour (about 5%), because the smart system favors the main road.",
              "A real installation needs approval from the road authority and professional commissioning."])

# ===== PART 2 =====
S += [PageBreak(), Paragraph("Part 2. Putting the UI on GitHub", H2),
      Paragraph("The user interface is a single web page, <b>corridor.html</b> (the one-intersection version is <b>index.html</b>). "
                "It needs no installation or server: the browser runs it. GitHub can store the files and also host them as a free website using GitHub Pages.", B),
      Paragraph("Before you start", H3)]
S += steps(["Make a free account at github.com and confirm your email.",
            "Unzip <b>traffic_signal_sim.zip</b> on your computer. You will upload the files inside the folder, not the zip file itself.",
            "Check that you can see <b>corridor.html</b>, <b>index.html</b>, <b>README.md</b> and the other files in the unzipped folder."])
S += [Paragraph("Option A: upload in the browser (easiest, no software)", H3)]
S += steps(["On github.com click the <b>+</b> at the top right and choose <b>New repository</b>.",
            "Give it a name such as <b>traffic-signal-sim</b>. Choose <b>Public</b> (GitHub Pages is free for public repositories). Click <b>Create repository</b>.",
            "On the empty repository page click <b>uploading an existing file</b>.",
            "Drag all the files and folders from the unzipped folder into the page (including the <b>tests</b> folder), or use <b>choose your files</b>.",
            "Wait for the upload to finish, write a short message such as &quot;First upload&quot;, and click <b>Commit changes</b>."])
S += [Paragraph("Option B: from VS Code (best if you will keep editing)", H3)]
S += steps(["In VS Code choose <b>File, Open Folder</b> and select the unzipped project folder.",
            "Open the <b>Source Control</b> icon in the left bar and click <b>Initialize Repository</b>.",
            "Type a message such as &quot;First upload&quot; in the box, click <b>Commit</b> and accept staging all changes.",
            "Click <b>Publish Branch</b>. VS Code asks you to sign in to GitHub in the browser; allow it.",
            "Choose <b>Publish to GitHub public repository</b> and keep all files ticked. Your repository now exists on github.com."])
S += [Paragraph("Option C: command line", H3),
      Paragraph("First create an empty repository on github.com (no README), then in the VS Code terminal (Ctrl+`) run these one at a time, replacing YOUR-USERNAME:", ParagraphStyle("KN2", parent=B, keepWithNext=1)),
      Spacer(1, 3),
      code("git init\ngit add .\ngit commit -m \"First upload\"\ngit branch -M main\n"
           "git remote add origin https://github.com/YOUR-USERNAME/traffic-signal-sim.git\ngit push -u origin main"),
      Paragraph("GitHub no longer accepts your account password for pushing. A browser sign-in window will open the first time (or use a personal access token).", SM),
      Paragraph("Make it a live website with GitHub Pages", H3)]
S += steps(["Open your repository on github.com and click <b>Settings</b>.",
            "In the left menu click <b>Pages</b>.",
            "Under <b>Build and deployment</b>, set Source to <b>Deploy from a branch</b>.",
            "Choose branch <b>main</b>, folder <b>/ (root)</b>, and click <b>Save</b>.",
            "Wait one to two minutes and refresh the page. A banner shows your address."])
S += [Paragraph("Your website addresses will be:", ParagraphStyle("KN", parent=B, keepWithNext=1)),
      code("https://YOUR-USERNAME.github.io/traffic-signal-sim/corridor.html"),
      Paragraph("This is the road with two lights, including follow mode.", SM),
      code("https://YOUR-USERNAME.github.io/traffic-signal-sim/"),
      Paragraph("This is the single-intersection page (index.html).", SM),
      Paragraph("Tip: if you want the two-light page to open at the main address, rename <b>corridor.html</b> to <b>index.html</b> (and rename the old index.html first, for example to single.html).", SM),
      Paragraph("Updating the page later", H3)]
S += bullets(["<b>Browser:</b> open the file on GitHub, click the pencil icon, edit, and click <b>Commit changes</b>. Or use <b>Add file, Upload files</b> to replace it.",
              "<b>VS Code:</b> edit the file, then in Source Control write a message, click <b>Commit</b>, then <b>Sync Changes</b>.",
              "<b>Command line:</b> <font face='Courier'>git add .</font>, <font face='Courier'>git commit -m \"Update\"</font>, <font face='Courier'>git push</font>.",
              "The website refreshes about a minute after each change. If you still see the old version, hard refresh the browser."])
S += [Paragraph("Troubleshooting", H3),
      table([["Problem", "Fix"],
             ["The address shows a 404 page", "Pages may still be deploying (wait two minutes). Check Settings, Pages shows the branch main and folder root. File names are case sensitive: corridor.html must be typed exactly."],
             ["Pages option is missing or says upgrade", "The repository is private. Make it Public in Settings, General, Danger Zone, Change visibility."],
             ["The page is blank", "Make sure you uploaded the files themselves, not the zip, and that corridor.html is in the top level of the repository, not inside another folder."],
             ["Changes do not appear", "Wait a minute, then hard refresh (Ctrl+Shift+R, or clear the browser cache on a phone)."],
             ["Push asks for a password and fails", "Use the browser sign-in from VS Code or create a personal access token in GitHub Settings, Developer settings."]],
            [2.2*inch, 4.7*inch]),
      Paragraph("Final checklist", H3)]
S += bullets(["Repository created and set to Public.", "All project files uploaded to the top level.",
              "GitHub Pages turned on (main, root).", "Both addresses open in a browser and the bottom control bar works.",
              "Your repository link and website link saved for the presentation."])

doc = SimpleDocTemplate("/mnt/user-data/outputs/2_How_It_Works_and_GitHub_Guide.pdf", pagesize=letter,
                        leftMargin=0.7*inch, rightMargin=0.7*inch, topMargin=0.7*inch, bottomMargin=0.7*inch,
                        title="Smart Traffic Lights: How It Works and GitHub Guide", author="Traffic simulation project")
doc.build(S)
print("ok")
