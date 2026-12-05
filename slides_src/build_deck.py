"""Builds TAGE_slides.pptx (heading + diagram per slide, notes in speaker-notes) and TAGE_slides_guide.pdf.
Run: python build_deck.py   (needs python-pptx, reportlab, Pillow; soffice + pdftoppm for the thumbnails)"""
import os, subprocess, sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import SLIDES

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
IMG = os.path.join(HERE, "img"); PPTX = os.path.join(ROOT, "TAGE_slides.pptx"); GUIDE = os.path.join(ROOT, "TAGE_slides_guide.pdf")
NAVY = RGBColor(0x1F, 0x3A, 0x5F); TEAL = RGBColor(0x2A, 0x9D, 0x8F)
clean = lambda s: s.replace("`", "")

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]


def textbox(sl, x, y, w, h, text, size, bold=False, color=NAVY, align=PP_ALIGN.LEFT):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.alignment = align; r = p.add_run(); r.text = text
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Arial"
    return tb


# title slide
s = prs.slides.add_slide(blank)
bg = s.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
textbox(s, 0.8, 2.2, 11.7, 1.8, "Implementing & Evaluating a Simplified TAGE Branch Predictor in ChampSim", 38, True, RGBColor(255, 255, 255))
textbox(s, 0.8, 4.4, 11.7, 0.6, "Bimodal vs gshare vs TAGE · MPKI and IPC · tables, history lengths, storage", 20, False, RGBColor(0xE9, 0xC4, 0x6A))
textbox(s, 0.8, 5.4, 11.7, 0.5, "Advanced Computer Architecture · Project P14", 16, False, RGBColor(0xDD, 0xE3, 0xEA))
s.notes_slide.notes_text_frame.text = "Title. Say what the project is: we implement a simplified TAGE predictor in ChampSim and compare it with bimodal and gshare."

for i, (title, img, say, why) in enumerate(SLIDES, start=2):
    s = prs.slides.add_slide(blank)
    bar = s.shapes.add_shape(1, 0, 0, Inches(0.25), Inches(1.0)); bar.fill.solid(); bar.fill.fore_color.rgb = TEAL; bar.line.fill.background()
    textbox(s, 0.5, 0.18, 12, 0.8, title, 30, True)
    pic_w = 12.3
    s.shapes.add_picture(os.path.join(IMG, img + ".png"), Inches((13.333 - pic_w) / 2), Inches(1.2), width=Inches(pic_w))
    textbox(s, 12.3, 7.05, 0.9, 0.3, str(i), 11, False, RGBColor(0x88, 0x88, 0x88), PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = "SAY:\n" + "\n".join("- " + clean(x) for x in say) + "\n\nWHY IT IS DONE THIS WAY:\n" + "\n".join("- " + clean(x) for x in why)
prs.save(PPTX); print("saved", PPTX)

# ---------- thumbnails via LibreOffice ----------
tmp = os.path.join(HERE, "_render"); os.makedirs(tmp, exist_ok=True)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, PPTX], check=True, capture_output=True)
subprocess.run(["pdftoppm", "-r", "80", "-png", os.path.join(tmp, "TAGE_slides.pdf"), os.path.join(tmp, "s")], check=True)
thumbs = sorted(f for f in os.listdir(tmp) if f.startswith("s-") and f.endswith(".png"))

# ---------- guide PDF ----------
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle, KeepTogether

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=colors.HexColor("#1F3A5F"), fontSize=17, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=colors.HexColor("#2A9D8F"), fontSize=11.5, spaceBefore=6, spaceAfter=2)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=9.6, leading=12.6)
BUL = ParagraphStyle("BU", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=2)
SM = ParagraphStyle("SM", parent=BODY, fontSize=8.6, leading=11)


def esc(t): return clean(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def bullets(items, style=BUL): return [Paragraph(esc(x), style, bulletText="•") for x in items]


story = []
story += [Paragraph("TAGE project: slide-by-slide speaking guide", H1),
          Paragraph("The slides show only a heading and a diagram. This guide gives, for each slide, what to say and why each choice was made. "
                    "Read part A first for the story; part B follows the slides; part C checks your handwritten notes and the report; part D has likely questions; part E is a glossary.", BODY),
          Paragraph("A. The story in 30 seconds", H2)]
story += bullets([
    "A CPU must guess branch directions to keep its pipeline full; a wrong guess costs about 15 cycles. Better prediction = higher IPC.",
    "Bimodal learns each branch's bias but has no history. gshare adds one fixed-length history but has no tags, so branches alias.",
    "TAGE uses several tagged tables with geometrically increasing history lengths. The longest tag-matching table predicts; mispredictions allocate longer-history entries; useful counters protect good entries and aging frees stale ones.",
    "We implemented a simplified TAGE (base + 4 tagged tables) in ChampSim and compared it at equal storage with bimodal and gshare on 3 SPEC traces, then varied the number of tables, the history lengths and the storage.",
    "Result: 26-55% fewer mispredictions than gshare; a 4 KB TAGE beats a 64 KB gshare on two traces; 4 tables and lengths 5..130 are a robust default."])
story.append(PageBreak())
story.append(Paragraph("B. Slide by slide", H1))
for n, ((title, img, say, why), th) in enumerate(zip(SLIDES, thumbs[1:]), start=2):
    block = [Paragraph(f"Slide {n}: {esc(title)}", H1), Image(os.path.join(tmp, th), width=15.5 * cm, height=15.5 * cm * 7.5 / 13.333),
             Paragraph("What to say", H2)] + bullets(say) + [Paragraph("Why it is done this way", H2)] + bullets(why)
    story += block + [PageBreak()]

# C. cross-check
story += [Paragraph("C. Your handwritten notes and the report: what is covered, what was missing", H1),
          Paragraph("Covered by your notes (and used in the slides): 2-bit counter and hysteresis, GHR, bimodal and aliasing, gshare, the TAGE idea, geometric lengths, three components of an entry (tag, counter, u), allocation, update, alternate prediction, tag vs index, history folding with a worked example, the three-situation u table, the small 8-entry example.", BODY),
          Paragraph("Blank headings in your notes, now answered", H2)]
story += bullets(["Aging: slide 24. Halve all u counters every 2^18 updates so stale entries can be replaced; without it the tables freeze.",
                  "Why XOR: slide 18. It gives an even 50% ones, uses one gate, adds no storage; AND/OR are skewed and concatenation needs a larger index.",
                  "History length vs accuracy: slide 30 (data from E3). U-shaped curve: too short misses long patterns, too long adds noise; 5-10 shortest and 60-130 longest are best in our runs."])
story += [Paragraph("Points to correct or sharpen in your notes", H2)]
story += bullets(["Alternate prediction: your notes say the alternate is used when the provider is newly allocated. That is the paper's USE_ALT_ON_NA. We have since implemented it as an optional switch (E5); the default leaves it off. Originally it used the alternate only to update u. Say this if asked.",
                  "Your notes use history lengths 4, 8, 16, 32 and say 'increase 2x'. That is a fine illustration, but our implementation uses 5, 15, 44, 130 (about 3x), the paper's example lengths.",
                  "The 'PC bit selection' note: in our code the index and tag use the low bits of PC (after dropping the 2 byte-offset bits) XOR the folded history, not a separate slice of bits.",
                  "The note 'if the last 2 PC bits are the same in all branches, shift them away' is the reason we drop the lowest 2 bits of the PC."])
story += [Paragraph("What the report (TAGE_report.pdf) does not contain, and is now in the slides", H2)]
story += bullets(["Why prediction is needed and what a misprediction costs (pipeline picture), slides 4-5 (plus the fork analogy, slide 3).",
                  "The 2-bit counter, the GHR and the hysteresis idea defined from scratch, slides 7-8.",
                  "A worked folding example, slide 17, and the reason for XOR, slide 18.",
                  "Architecture and flow diagrams (the report has only result charts), slides 15, 20, 21, 22, 23 and the worked example, slide 21.",
                  "Pros and cons of every predictor type, slides 13 and 33.",
                  "The report is limited to 3 pages, so I did not change it. If you want, a few sentences on the counter/GHR definitions and on why XOR could be added to Section 2."])
story.append(PageBreak())

# D. Q&A
qa = [("Why not just make gshare bigger?", "Its curve keeps improving but slowly (11.7 → 7.1 MPKI from 4 to 64 KB) and it still has one history length and aliasing. TAGE at 4 KB (8.1) already matches gshare at 16-32 KB."),
      ("Why are the history lengths geometric?", "Few branches need very long history, many need short. A geometric series gives many short tables and still reaches far (5 to 130) with only 4 tables."),
      ("What is a tag for?", "It tells whether the entry found by the index belongs to this branch and history, which removes most aliasing. Partial (9 bits) because full tags are too expensive; false match chance about 1/512."),
      ("What are the provider and the alternate?", "Provider: longest-history table that hits. Alternate: the next hit or the base. u of the provider rises when it is right and the alternate wrong."),
      ("When do you allocate a new entry?", "Only on a misprediction, in a longer-history table whose entry has u = 0 (first such table in our version). If none is free, decrement u of the candidates."),
      ("Why do you age u?", "Otherwise old entries stay protected forever and the tables stop learning. Halving every 2^18 updates lets stale entries become replaceable."),
      ("How is the 9 KB computed?", "Base 8192 x 2 bits = 2 KB; 4 tables x 1024 entries x (9+3+2 = 14 bits) = 7 KB; total 9 KB. History registers are not counted for any predictor."),
      ("Why penalty 15?", "The default 1 cycle hides the cost of mispredictions; real cores lose about 15-20 cycles."),
      ("Did more tables always help?", "Up to 4 at equal storage, yes (9.54 → 7.71 → 5.87 MPKI for 1, 2, 4 tables). 6 tables at 12.5 KB did not beat 4 tables at 16 KB, but those storages differ so it is inconclusive."),
      ("What did you not implement?", "multi-entry allocation, path history, loop predictor, statistical corrector, speculative history repair. (USE_ALT_ON_NA, tag-width and update-policy studies were added later as E4/E5.) Zero-tag initialisation can cause false hits; effect not measured."),
      ("Are the results reliable?", "Trends are consistent across three traces, but each setting ran once on 20M instructions, so differences of a few percent should not be ranked.")]
story.append(Paragraph("D. Likely questions and short answers", H1))
for q, a in qa: story += [Paragraph("<b>Q: " + esc(q) + "</b>", BODY), Paragraph(esc(a), BODY), Spacer(1, 4)]
story.append(Paragraph("E. Glossary", H1))
gl = [["Term", "Meaning"], ["Branch", "Instruction that may change the next instruction address (if, loop, call)"], ["Misprediction", "Predicted direction differed from the real one; pipeline is flushed"],
      ["MPKI", "Mispredictions per 1000 instructions (lower is better)"], ["IPC", "Instructions per cycle (higher is better)"], ["PC", "Program counter, the address of the branch instruction"],
      ["GHR", "Global history register: last n branch outcomes"], ["Aliasing", "Two different branches/histories sharing one table entry"], ["Tag", "Small hash stored in an entry to identify its owner"],
      ["Provider / Alternate", "Longest hitting table / next hitting table (or base)"], ["u (useful counter)", "How valuable an entry is; protects it from replacement"],
      ["Folding", "XOR-ing chunks of a long history down to a short index/tag"], ["Warm-up", "Instructions run before measuring so tables are trained"]]
t = Table([[Paragraph(esc(c), SM) for c in r] for r in gl], colWidths=[4 * cm, 13 * cm])
t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDE6F0")), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
story.append(t)

SimpleDocTemplate(GUIDE, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.6 * cm, bottomMargin=1.5 * cm, title="TAGE slides speaking guide").build(story)
print("saved", GUIDE)
