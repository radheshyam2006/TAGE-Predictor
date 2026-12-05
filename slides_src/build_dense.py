"""Builds the dense deck TAGE_slides.pptx (19 slides: diagram + key points + why + speaker notes) and TAGE_slides_guide.pdf.
Run after diagrams.py, diagrams2.py, diagrams3.py. Needs python-pptx, reportlab; soffice + pdftoppm for thumbnails."""
import os, subprocess, sys, shutil
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content_dense import SLIDES
import stats as S

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
IMG = os.path.join(HERE, "img"); PPTX = os.path.join(ROOT, "TAGE_slides.pptx"); GUIDE = os.path.join(ROOT, "TAGE_slides_guide.pdf")
rgb = lambda h: RGBColor.from_string(h.lstrip("#"))
NAVY, TEAL, ORANGE, LIGHT, DARK, WHITE = rgb("1F3A5F"), rgb("2A9D8F"), rgb("E76F51"), rgb("EEF1F5"), rgb("222222"), rgb("FFFFFF")
clean = lambda s: s.replace("`", "")

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]


def rect(sl, x, y, w, h, fill, line=None):
    r = sl.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h)); r.fill.solid(); r.fill.fore_color.rgb = fill
    if line is None: r.line.fill.background()
    else: r.line.color.rgb = line; r.line.width = Pt(1.25)
    r.shadow.inherit = False
    return r


def text(sl, x, y, w, h, runs, anchor=MSO_ANCHOR.TOP):
    """runs: list of paragraphs; each paragraph = (text, size, bold, color, bullet?)"""
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.08); tf.margin_top = tf.margin_bottom = Inches(0.04)
    for i, (t, size, bold, color, bul) in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(5 if bul else 2)
        if bul:
            r0 = p.add_run(); r0.text = "▸ "; r0.font.size = Pt(size); r0.font.color.rgb = TEAL; r0.font.bold = True; r0.font.name = "Arial"
        r = p.add_run(); r.text = clean(t); r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Arial"
    return tb


# ---- title slide
s = prs.slides.add_slide(blank)
rect(s, 0, 0, 13.333, 7.5, NAVY); rect(s, 0, 5.2, 13.333, 0.08, TEAL)
text(s, 0.8, 1.6, 11.7, 1.8, [("Implementing and Evaluating a Simplified TAGE Branch Predictor", 38, True, WHITE, False)])
text(s, 0.8, 3.5, 11.7, 1.4, [("Bimodal vs gshare vs TAGE in ChampSim · " + f"{S.N} SPEC traces · {S.nruns} simulations", 20, False, rgb("E9C46A"), False),
                              ("Tables · history lengths · storage · tags · update policy", 18, False, rgb("DDE3EA"), False)])
text(s, 0.8, 5.6, 11.7, 0.5, [("Advanced Computer Architecture · Project P14", 16, False, rgb("DDE3EA"), False)])
s.notes_slide.notes_text_frame.text = ("We implemented a simplified TAGE predictor in ChampSim and compared it at equal storage with bimodal and gshare, "
                                       "then varied the number of tables, the history lengths, the storage, the tag width and the update policy.")

idx = {d["img"]: n for n, d in enumerate(SLIDES, start=2) if d.get("img")}
for n, d in enumerate(SLIDES, start=2):
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, 0.18, 1.25, TEAL)
    text(s, 0.4, 0.12, 12.5, 0.65, [(d["title"], 28, True, NAVY, False)])
    if d.get("index"):
        for k, (name, key) in enumerate(d["index"]):
            col, row = k % 2, k // 2
            x, y = 0.6 + col * 6.3, 1.5 + row * 1.12
            rect(s, x, y, 5.9, 0.9, LIGHT)
            rect(s, x, y, 0.9, 0.9, NAVY if k % 2 == 0 else TEAL)
            text(s, x, y, 0.9, 0.9, [(f"{k + 1}", 22, True, WHITE, False)], anchor=MSO_ANCHOR.MIDDLE).text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
            text(s, x + 1.05, y, 3.95, 0.9, [(name, 17, True, NAVY, False)], anchor=MSO_ANCHOR.MIDDLE)
            text(s, x + 5.0, y, 0.85, 0.9, [(f"{idx[key]}", 14, False, rgb("888888"), False)], anchor=MSO_ANCHOR.MIDDLE)
        text(s, 12.4, 7.12, 0.8, 0.3, [(str(n), 10, False, rgb("888888"), False)])
        s.notes_slide.notes_text_frame.text = clean(d["script"])
        continue
    text(s, 0.4, 0.76, 12.5, 0.5, [(d["msg"], 15, False, TEAL, False)])
    pic_w = 8.3; s.shapes.add_picture(os.path.join(IMG, d["img"] + ".png"), Inches(0.3), Inches(1.4), width=Inches(pic_w))  # 3.87" tall
    # why strip under the picture
    rect(s, 0.3, 5.42, pic_w, 1.78, LIGHT)
    text(s, 0.4, 5.47, pic_w - 0.2, 1.7, [("WHY IT IS DONE THIS WAY", 11, True, ORANGE, False)] + [(w, 13 if sum(len(x) for x in d["why"]) < 260 else 12, False, DARK, True) for w in d["why"]])
    # key points panel
    rect(s, 8.8, 1.4, 4.25, 5.8, WHITE, line=rgb("C9D3DF"))
    rect(s, 8.8, 1.4, 4.25, 0.42, NAVY)
    text(s, 8.85, 1.42, 4.1, 0.4, [("KEY POINTS", 12, True, WHITE, False)], anchor=MSO_ANCHOR.MIDDLE)
    tot = sum(len(x) for x in d["points"]); size = 14 if tot < 380 else 13 if tot < 500 else 12 if tot < 620 else 11.5
    text(s, 8.85, 1.9, 4.15, 5.25, [(x, size, False, DARK, True) for x in d["points"]])
    text(s, 12.4, 7.12, 0.8, 0.3, [(str(n), 10, False, rgb("888888"), False)])
    s.notes_slide.notes_text_frame.text = clean(d["script"]) + "\n\nKEY POINTS:\n" + "\n".join("- " + clean(x) for x in d["points"]) + "\n\nWHY:\n" + "\n".join("- " + clean(x) for x in d["why"])
prs.save(PPTX); print("saved", PPTX, len(prs.slides._sldIdLst), "slides")

# ---- thumbnails
tmp = os.path.join(HERE, "_render"); os.makedirs(tmp, exist_ok=True)
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, PPTX], check=True, capture_output=True)
subprocess.run(["pdftoppm", "-r", "80", "-png", os.path.join(tmp, "TAGE_slides.pdf"), os.path.join(tmp, "s")], check=True)
thumbs = sorted(f for f in os.listdir(tmp) if f.startswith("s-") and f.endswith(".png"))

# ---- guide PDF
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=colors.HexColor("#1F3A5F"), fontSize=16, spaceAfter=5)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=colors.HexColor("#2A9D8F"), fontSize=11.5, spaceBefore=5, spaceAfter=2)
BODY = ParagraphStyle("B", parent=ss["BodyText"], fontSize=9.8, leading=13)
BUL = ParagraphStyle("BU", parent=BODY, leftIndent=12, bulletIndent=2, spaceAfter=2)
SM = ParagraphStyle("SM", parent=BODY, fontSize=8.8, leading=11.5)
esc = lambda t: clean(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
bullets = lambda items: [Paragraph(esc(x), BUL, bulletText="•") for x in items]

story = [Paragraph("TAGE project: speaking guide for the slides", H1),
         Paragraph(f"The deck has {len(SLIDES) + 1} slides. Each slide carries a key message, a diagram, key points and a 'why' strip; "
                   "the speaker notes hold a short script. This guide repeats that per slide with a larger picture, then checks your handwritten notes, "
                   "lists likely viva questions and ends with a glossary.", BODY),
         Paragraph("A. The story in 30 seconds", H2)]
story += bullets([
    "A core predicts branch directions to keep fetching; a wrong guess squashes the younger instructions. The cost varies per branch (time until it executes) plus a fixed redirect penalty, which we set to 15 cycles in ChampSim.",
    "Bimodal learns each branch's bias but has no history. gshare adds one fixed-length history but has no tags, so branches alias.",
    "TAGE keeps several tagged tables with geometrically increasing history lengths; the longest table that recognises the situation predicts.",
    f"We built a simplified TAGE (base + 4 tagged tables, 9 KB) in ChampSim and ran {S.nruns} simulations on {S.N} SPEC traces.",
    f"TAGE makes {S.min(S.red_vs_gs_all) if False else min(S.red_vs_gs_all):.0f}-{max(S.red_vs_gs_all):.0f}% fewer mispredictions than gshare at equal storage and "
    f"+{(S.ipc16['tage'] / S.ipc16['gshare'] - 1) * 100:.1f}% geomean IPC; 4 tables, lengths 5..130 and 9-bit tags are a good default; useful counters are the key policy piece."])
story.append(PageBreak())
for (n, d), th in zip(enumerate(SLIDES, start=2), thumbs[1:]):
    story += [Paragraph(f"Slide {n}: {esc(d['title'])}", H1), Paragraph("<i>" + esc(d["msg"]) + "</i>", BODY), Spacer(1, 4),
              Image(os.path.join(tmp, th), width=16 * cm, height=16 * cm * 7.5 / 13.333),
              Paragraph("Script (say this)", H2), Paragraph(esc(d["script"]), BODY)]
    if d["points"]: story += [Paragraph("Key points on the slide", H2)] + bullets(d["points"]) + [Paragraph("Why it is done this way", H2)] + bullets(d["why"])
    story.append(PageBreak())

story += [Paragraph("C. Your handwritten notes and the report: what is covered, what was missing", H1),
          Paragraph("Covered by your notes and used in the slides: 2-bit counter and hysteresis, GHR, bimodal and aliasing, gshare, the TAGE idea, geometric lengths, the three fields of an entry (tag, counter, u), allocation, update, alternate prediction, tag vs index, history folding with a worked example, the u update table, the small 8-entry example.", BODY),
          Paragraph("Blank headings in your notes, now answered", H2)]
story += bullets([f"Aging: slide {idx['y_worked']} (and E5 on slide {idx['x_e45']}). Halve all u counters every 2^18 updates so stale entries can be replaced; without it MPKI rises by {S.e5mean['no_aging']:.1f}% on average.",
                  f"Why XOR: slides {idx['y_base']} and {idx['y_arch']} (said aloud, not on a slide). XOR mixes PC and history into a fixed-width index with one gate per bit and a balanced output; AND/OR are biased towards 0/1 and concatenation needs a larger index.",
                  f"History length vs accuracy: slide {idx['x_e3']}. U-shaped: too short misses long patterns, too long spreads each table over rarely repeated histories."])
story += [Paragraph("Points to correct or sharpen in your notes", H2)]
story += bullets(["Alternate prediction: your notes say the alternate is used when the provider is newly allocated. That is the paper's USE_ALT_ON_NA. It is now implemented as an optional switch and measured in E5; the default leaves it off.",
                  "Your notes use history lengths 4, 8, 16, 32 (×2). Fine as an illustration; our implementation uses 5, 15, 44, 130 (about ×3), the paper's lengths.",
                  "'PC bit selection': in our code the index and tag use the low PC bits (after dropping the 2 byte-offset bits) XOR the folded history.",
                  "'If the last 2 PC bits are the same in all branches, shift them away' is why the code drops the lowest 2 PC bits."])
story += [Paragraph("What TAGE_report.pdf does not contain and the slides now cover", H2)]
story += bullets([f"Why prediction is needed and what a misprediction costs: slide {idx['y_why']}.", f"Counter, GHR and hysteresis from scratch: slide {idx['d04_blocks']}.",
                  f"Architecture (with the index/tag hash) and worked example: slides {idx['y_arch']} and {idx['y_worked']}.",
                  f"Comparison of all three predictors: slide {idx['y_compare']}.", f"The {S.N}-trace results, IPC analysis, tag width and policy studies: slides {idx['x_e1_traces']}-{idx['x_e45']}."])
story.append(PageBreak())
qa = [("Why not just make gshare bigger?", f"It improves slowly ({sum(S.E1('gshare', 4, t) for t in S.TRACES) / S.N:.2f} → {sum(S.E1('gshare', 64, t) for t in S.TRACES) / S.N:.2f} MPKI from 4 to 64 KB) and keeps one history length and aliasing. A 4 KB TAGE averages {sum(S.E1('tage', 4, t) for t in S.TRACES) / S.N:.2f}."),
      ("Why geometric history lengths?", f"Many branches need short history, few need long; a geometric series gives several short tables and still reaches 130 with 4 tables. Linear spacing was {(S.lin / S.geo - 1) * 100:.0f}% worse."),
      ("What is a tag for, and why 9 bits?", f"It checks that the indexed entry belongs to this branch and history. 9 bits gives a false match about 1 in 512; 4-bit tags raised MPKI to {S.e4[4]:.2f} from {S.e4[9]:.2f}."),
      ("Provider and alternate?", "Provider: longest-history table that hits. Alternate: the next hit, or the base. u of the provider rises when it is right and the alternate wrong."),
      ("When do you allocate?", "Only on a misprediction, in the first longer-history table whose entry has u = 0. If none is free, decrement u of the candidates."),
      ("Why age u?", f"Otherwise old entries stay protected forever and the tables stop learning. Without aging MPKI rose by {S.e5mean['no_aging']:.1f}% on average."),
      ("How is 9 KB computed?", "Base 8192 × 2 bits = 2 KB; 4 tables × 1024 × (9 + 3 + 2) bits = 7 KB. History registers are not counted for any predictor."),
      ("Is a misprediction always 15 cycles?", "No. In ChampSim fetch stops at a mispredicted branch and resumes 'mispredict_penalty' cycles after the branch executes. "
       "The wait until it executes varies per branch (pipeline depth, queue occupancy, operand readiness); only the redirect penalty is fixed. "
       "ChampSim's default is 1, which hides most of the cost; we set 15 for every run. IPC depends on this choice, MPKI does not."),
      ("Where do 5, 15, 44, 130 come from?", "A geometric series L(i) = Lmin · r^(i-1) with Lmin = 5 and Lmax = 130 over 4 tables: r = (130/5)^(1/3) = 2.96, giving 5, 14.8, 43.9, 130, rounded to 5, 15, 44, 130. "
       "Lmin = 5 serves branches that need only a short context; Lmax = 130 catches correlation with distant branches. The ratio keeps the short lengths close together (most branches need a short or medium history) "
       f"and still reaches 130 with four tables. E3 confirms it: linear spacing 5, 47, 88, 130 is {(S.lin / S.geo - 1) * 100:.0f}% worse, and the optimum of the longest length is broad around 130."),
      ("Do you use only 2-bit counters?", "No. Bimodal, gshare and TAGE's base table T0 use 2-bit counters (0..3). TAGE's tagged tables T1-T4 use a 3-bit signed counter, -4..+3: ctr >= 0 predicts taken. "
       "So ctr = -1 is a legal value: weakly not-taken. A new entry starts at 0 if the outcome was taken and -1 if not taken, the two weakest states."),
      ("On a misprediction, is the entry pushed to a higher table?", "No entry moves. The provider's entry stays and its counter is trained. Additionally one new entry is created in a longer-history table "
       "(the first table above the provider whose entry at that index has u = 0). Next time the same (PC, history) occurs, the longer table hits and becomes the provider. If the provider was already T4 nothing is allocated."),
      ("Provider and alternate agree, and both are wrong: what happens?", "u is not changed, because u only records whether the provider did better or worse than the alternate, and here they made the same prediction. "
       "The provider's counter is still moved toward the outcome, and since the final prediction was wrong, a new entry is still allocated in a longer table."),
      ("Why do the slides show tag = PC ⊕ fold(h) only?", "That is the idea. Our code adds a second fold of width 8 shifted by 1 to the tag (as in Seznec's code) so that tag bits are not the same function of history as index bits; "
       "it is a detail of the hash, not a separate mechanism."),
      ("Did more tables always help?", f"Average MPKI at 16 KB: 1 table {S.e2[1]:.2f}, 2 {S.e2[2]:.2f}, 4 {S.e2[4]:.2f}, 8 {S.e2[8]:.2f}. Most of the gain comes by 4 tables."),
      ("Does lower MPKI always mean higher IPC?", f"Almost: every extra MPKI cost about {-sum(S.slopes.values()) / S.N:.1f}% IPC on average, but less on traces that wait on memory."),
      ("What did you not implement?", "Random multi-table allocation, path history, loop predictor, statistical corrector, speculative history repair, a valid bit."),
      ("Are the results reliable?", f"Trends hold on all {S.N} traces, but each setting ran once on 20M instructions; gaps of 1-2% should not be ranked.")]
story.append(Paragraph("D. Likely questions and short answers", H1))
for q, a in qa: story += [Paragraph("<b>Q: " + esc(q) + "</b>", BODY), Paragraph(esc(a), BODY), Spacer(1, 4)]
story.append(Paragraph("E. Glossary", H1))
gl = [["Term", "Meaning"], ["Branch", "Instruction that may change the next instruction address (if, loop, call)"], ["Misprediction", "Predicted direction differed from the real one; pipeline is flushed"],
      ["MPKI", "Mispredictions per 1000 instructions (lower is better)"], ["IPC", "Instructions per cycle (higher is better)"], ["PC", "Program counter: address of the branch"],
      ["GHR", "Global history register: last n branch outcomes"], ["Aliasing", "Two branches or histories sharing one table entry"], ["Tag", "Small hash stored in an entry to identify its owner"],
      ["Provider / Alternate", "Longest hitting table / next hitting table (or base)"], ["u (useful counter)", "How valuable an entry is; protects it from replacement"],
      ["USE_ALT_ON_NA", "Use the alternate prediction while the provider entry is newly allocated"], ["Folding", "XOR-ing chunks of a long history down to a short index or tag"], ["Redirect penalty", "Fixed cycles added after a mispredicted branch executes before fetch resumes (ChampSim parameter, 15 here)"],
      ["Warm-up", "Instructions run before measuring so tables are trained"]]
t = Table([[Paragraph(esc(c), SM) for c in r] for r in gl], colWidths=[4 * cm, 13 * cm])
t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDE6F0")), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
story.append(t)
SimpleDocTemplate(GUIDE, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.5 * cm, bottomMargin=1.5 * cm, title="TAGE slides speaking guide").build(story)
shutil.rmtree(tmp); print("saved", GUIDE)
