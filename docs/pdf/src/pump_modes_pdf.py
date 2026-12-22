"""Build docs/pdf/Pump_Modes_Guide.pdf: how the ESP32 pump modes reach the EC/pH target (Full_code.ino).

Run:  python docs/pdf/src/pump_modes_pdf.py            (writes docs/pdf/Pump_Modes_Guide.pdf)
      python docs/pdf/src/pump_modes_pdf.py out.pdf    (somewhere else)
Needs: pip install reportlab, and the DejaVu fonts (fonts-dejavu-core, already on Raspberry Pi OS / Ubuntu).
If the pump settings in Full_code.ino change, update the numbers here and rebuild.
"""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table,
                                TableStyle, KeepTogether, Flowable, PageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-B", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Serif-B", F + "DejaVuSerif-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Mono", F + "DejaVuSansMono.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Sans", normal="Sans", bold="Sans-B", italic="Sans", boldItalic="Sans-B")

BG, CARD, LINE = HexColor("#f7f6f3"), white, HexColor("#dcdad4")
TEXT, INK, MUTED = HexColor("#2f3437"), HexColor("#111111"), HexColor("#787774")
GOOD, GOOD_BG = HexColor("#346538"), HexColor("#edf3ec")
WARN, WARN_BG = HexColor("#956400"), HexColor("#fbf3db")
BAD, BAD_BG = HexColor("#9f2f2d"), HexColor("#fdebec")
BLUE, BLUE_BG = HexColor("#2b5c94"), HexColor("#e7eff9")
HERO, HERO_NUM = HexColor("#1f3a22"), HexColor("#3b6340")

W, H = A4
M = 16 * mm

body = ParagraphStyle("b", fontName="Sans", fontSize=9.4, leading=13.6, textColor=TEXT, spaceAfter=5)
small = ParagraphStyle("s", parent=body, fontSize=8.2, leading=11.4, textColor=MUTED)
h2 = ParagraphStyle("h2", fontName="Serif-B", fontSize=13, leading=17, textColor=INK, spaceBefore=8, spaceAfter=4)
sec = ParagraphStyle("sec", fontName="Sans-B", fontSize=7.4, leading=10, textColor=GOOD, spaceBefore=6)
cell = ParagraphStyle("c", parent=body, fontSize=8.5, leading=11.6, spaceAfter=0)
cellb = ParagraphStyle("cb", parent=cell, fontName="Sans-B", textColor=INK)
bul = ParagraphStyle("bu", parent=body, leftIndent=10, bulletIndent=1, spaceAfter=2.5)


def code(s):
    return f'<font name="Mono" size="8.2" backColor="#efede7"> {s} </font>'


def bullets(items):
    return [Paragraph(t, bul, bulletText="•") for t in items]


class Box(Flowable):
    """Rounded card holding flowables, optionally with a coloured left bar (callout)."""
    def __init__(self, flows, width, fill=CARD, stroke=LINE, bar=None, pad=4 * mm):
        super().__init__()
        self.flows, self.w, self.fill, self.stroke, self.bar, self.pad = flows, width, fill, stroke, bar, pad

    def wrap(self, aw, ah):
        self.hs = [f.wrap(self.w - 2 * self.pad - (2 if self.bar else 0), ah)[1] for f in self.flows]
        self.h = sum(self.hs) + sum(getattr(f.style, "spaceAfter", 0) if hasattr(f, "style") else 0
                                   for f in self.flows[:-1]) + 2 * self.pad
        return self.w, self.h

    def draw(self):
        c = self.canv
        c.setFillColor(self.fill); c.setStrokeColor(self.stroke); c.setLineWidth(0.6)
        c.roundRect(0, 0, self.w, self.h, 7 if not self.bar else 4, fill=1, stroke=0 if self.bar else 1)
        if self.bar:
            c.setFillColor(self.bar); c.rect(0, 0, 2.2, self.h, fill=1, stroke=0)
        y = self.h - self.pad
        for f, hh in zip(self.flows, self.hs):
            y -= hh
            f.drawOn(c, self.pad + (2 if self.bar else 0), y)
            if hasattr(f, "style"):
                y -= f.style.spaceAfter


class ModeCards(Flowable):
    """Three side-by-side mode cards."""
    def __init__(self, width):
        super().__init__()
        self.w = width
        self.cards = [
            ("AUTO", GOOD, GOOD_BG, "Working toward the target",
             ["Default at every ESP32 boot.",
              "Sampling pump runs; readings count after 20 s of water flow.",
              "EC <b>or</b> pH off target 3 readings in a row → Pump A + B <b>ON</b>.",
              "Run until EC <b>and</b> pH are both on target 3 readings in a row."]),
            ("HOLD", BLUE, BLUE_BG, "Target reached",
             ["<b>All</b> pumps OFF, sampling pump included.",
              "Every 5 min: sampling pump runs 20 s, then a fresh judgement.",
              "Still on target → HOLD again.",
              "Off target → back to AUTO, Pump A + B run until fixed."]),
            ("MANUAL", WARN, WARN_BG, "You are in control",
             ["Serial commands switch each pump.",
              "No start delay on manual commands.",
              "Sampling pump stays on unless " + code("sampleoff") + ".",
              code("pumpauto") + " returns to AUTO."]),
        ]

    def wrap(self, aw, ah):
        self.cw = (self.w - 2 * 4 * mm) / 3
        self.paras = []
        hmax = 0
        for tag, col, bg, title, items in self.cards:
            ps = [Paragraph(title, ParagraphStyle("t", parent=cellb, fontSize=9.4, leading=12.5, spaceAfter=3))]
            ps += [Paragraph(t, ParagraphStyle("ci", parent=cell, fontSize=8.2, leading=11, leftIndent=8,
                                               bulletIndent=0, spaceAfter=2.2), bulletText="•") for t in items]
            hs = [p.wrap(self.cw - 8 * mm, ah)[1] for p in ps]
            h = sum(hs) + sum(p.style.spaceAfter for p in ps) + 18 * mm
            hmax = max(hmax, h)
            self.paras.append((ps, hs))
        self.h = hmax
        return self.w, self.h

    def draw(self):
        c = self.canv
        for i, ((tag, col, bg, *_), (ps, hs)) in enumerate(zip(self.cards, self.paras)):
            x = i * (self.cw + 4 * mm)
            c.setFillColor(CARD); c.setStrokeColor(LINE); c.setLineWidth(0.6)
            c.roundRect(x, 0, self.cw, self.h, 7, fill=1, stroke=1)
            c.setFillColor(col); c.rect(x + 0.3, self.h - 3, self.cw - 0.6, 2.7, fill=1, stroke=0)
            # pill
            c.setFont("Sans-B", 7.6)
            tw = c.stringWidth(tag, "Sans-B", 7.6)
            c.setFillColor(bg); c.roundRect(x + 4 * mm, self.h - 11 * mm, tw + 5 * mm, 5 * mm, 2.5 * mm, fill=1, stroke=0)
            c.setFillColor(col); c.drawString(x + 6.5 * mm, self.h - 11 * mm + 1.6 * mm, tag)
            y = self.h - 14 * mm
            for p, hh in zip(ps, hs):
                y -= hh
                p.drawOn(c, x + 4 * mm, y)
                y -= p.style.spaceAfter


class Flow(Flowable):
    """State diagram: BOOT → start delay → AUTO judge → Pump A+B ON / HOLD, with re-check loop."""
    def __init__(self, width, height=96 * mm):
        super().__init__()
        self.w, self.h = width, height

    def wrap(self, aw, ah):
        return self.w, self.h

    def box(self, cx, cy, w, h, lines, stroke, fill, tc=INK, r=6):
        c = self.canv
        c.setFillColor(fill); c.setStrokeColor(stroke); c.setLineWidth(1.1)
        c.roundRect(cx - w / 2, cy - h / 2, w, h, r, fill=1, stroke=1)
        n = len(lines)
        top = cy + (n - 1) * 5.6 - 2.8
        for i, s in enumerate(lines):
            c.setFillColor(tc if i == 0 else MUTED)
            c.setFont("Sans-B" if i == 0 else "Sans", 9 if i == 0 else 7.4)
            c.drawCentredString(cx, top - i * 11.2, s)

    def diamond(self, cx, cy, w, h, lines):
        c = self.canv
        p = c.beginPath()
        p.moveTo(cx, cy + h / 2); p.lineTo(cx + w / 2, cy); p.lineTo(cx, cy - h / 2); p.lineTo(cx - w / 2, cy); p.close()
        c.setFillColor(white); c.setStrokeColor(BLUE); c.setLineWidth(1.1)
        c.drawPath(p, fill=1, stroke=1)
        c.setFillColor(INK); c.setFont("Sans-B", 8.2)
        for i, s in enumerate(lines):
            c.drawCentredString(cx, cy + (len(lines) - 1) * 5 - 2.8 - i * 10, s)

    def arrow(self, pts, col=TEXT, label=None, lpos=None, lcol=None):
        c = self.canv
        c.setStrokeColor(col); c.setLineWidth(1.1)
        p = c.beginPath(); p.moveTo(*pts[0])
        for q in pts[1:]:
            p.lineTo(*q)
        c.drawPath(p, fill=0, stroke=1)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        import math
        a = math.atan2(y2 - y1, x2 - x1)
        s = 5.5
        c.setFillColor(col)
        h = c.beginPath(); h.moveTo(x2, y2)
        h.lineTo(x2 - s * math.cos(a - 0.4), y2 - s * math.sin(a - 0.4))
        h.lineTo(x2 - s * math.cos(a + 0.4), y2 - s * math.sin(a + 0.4)); h.close()
        c.drawPath(h, fill=1, stroke=0)
        if label:
            c.setFont("Sans-B", 7.4); c.setFillColor(lcol or col)
            c.drawCentredString(lpos[0], lpos[1], label)

    def draw(self):
        c = self.canv
        c.setFillColor(CARD); c.setStrokeColor(LINE); c.setLineWidth(0.6)
        c.roundRect(0, 0, self.w, self.h, 8, fill=1, stroke=1)
        W_ = self.w
        bw, bh = 40 * mm, 13 * mm
        y1 = self.h - 13 * mm
        xL, xC, xR = 26 * mm, W_ / 2, W_ - 26 * mm
        # row 1: boot -> start delay -> sampling pump on
        self.box(xL, y1, 36 * mm, bh, ["ESP32 boots", "mode = AUTO"], INK, INK, tc=white)
        self.box(xC, y1, bw, bh, ["Start delay", "sample 30 s · A/B 60 s"], MUTED, HexColor("#f1f0eb"))
        self.box(xR, y1, bw, bh, ["Sampling pump ON", "wait 20 s to settle"], GOOD, GOOD_BG)
        self.arrow([(xL + 18 * mm, y1), (xC - bw / 2, y1)])
        self.arrow([(xC + bw / 2, y1), (xR - bw / 2, y1)])
        # row 2: decision
        y2 = y1 - 32 * mm
        dw, dh = 54 * mm, 24 * mm
        self.diamond(xC, y2, dw, dh, ["EC 1.2–1.8 and", "pH 5.5–6.5?", "(3 readings in a row)"])
        self.arrow([(xR, y1 - bh / 2), (xR, y2 + 9 * mm), (xC + 10 * mm, y2 + 9 * mm)])
        # pumps on (left)
        self.box(xL + 4 * mm, y2, 44 * mm, bh, ["Pump A + B ON", "keep checking every 2 s"], BAD, BAD_BG)
        self.arrow([(xC - dw / 2, y2), (xL + 26 * mm, y2)], BAD, "NO", (xC - dw / 2 - 9 * mm, y2 + 3 * mm))
        # loop back from pumps to decision (under)
        self.arrow([(xL + 4 * mm, y2 - bh / 2), (xL + 4 * mm, y2 - 15 * mm), (xC - 9 * mm, y2 - 15 * mm),
                    (xC - 9 * mm, y2 - 8 * mm)], BAD)
        # hold (right)
        self.box(xR, y2, bw, bh, ["HOLD", "all pumps OFF"], BLUE, BLUE_BG)
        self.arrow([(xC + dw / 2, y2), (xR - bw / 2, y2)], GOOD, "YES", (xC + dw / 2 + 8 * mm, y2 + 3 * mm))
        # recheck loop
        y3 = y2 - 30 * mm
        self.box(xR, y3, bw, bh, ["Every 5 min", "re-check"], BLUE, white)
        self.arrow([(xR, y2 - bh / 2), (xR, y3 + bh / 2)], BLUE)
        self.arrow([(xR + bw / 2, y3), (xR + bw / 2 + 4 * mm, y3), (xR + bw / 2 + 4 * mm, y1 - bh / 2 - 6 * mm),
                    (xR + 8 * mm, y1 - bh / 2 - 6 * mm), (xR + 8 * mm, y1 - bh / 2)], BLUE,
                   "sampling pump ON again", (xR - 3 * mm, y1 - bh / 2 - 10 * mm))
        # override band
        c.setFillColor(BAD_BG); c.setStrokeColor(BAD); c.setLineWidth(0.8)
        c.roundRect(6 * mm, 5 * mm, 92 * mm, 12 * mm, 5, fill=1, stroke=1)
        c.setFillColor(BAD); c.setFont("Sans-B", 8.2)
        c.drawString(10 * mm, 12.3 * mm, "Overrides everything (even MANUAL)")
        c.setFont("Sans", 7.4); c.setFillColor(TEXT)
        c.drawString(10 * mm, 8.2 * mm, "Tank below 20 % for 3 readings → ALL pumps OFF")


def page_bg(c, doc):
    c.saveState()
    c.setFillColor(BG); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFont("Sans", 7.2); c.setFillColor(MUTED)
    if doc.page == 1:
        c.setFillColor(HERO); c.rect(0, H - 58 * mm, W, 58 * mm, fill=1, stroke=0)
        c.setFillColor(HERO_NUM); c.setFont("Serif-B", 44); c.drawRightString(W - M, H - 27 * mm, "P")
        c.setFillColor(HexColor("#b9d3a8")); c.setFont("Sans-B", 7.6)
        c.drawString(M, H - 17 * mm, "HYDRO · INNOVATION 2026 · PUMP CONTROL")
        c.setFillColor(white); c.setFont("Serif-B", 24); c.drawString(M, H - 30 * mm, "Pump Modes")
        c.setFillColor(HexColor("#d5ddcd")); c.setFont("Sans", 10)
        c.drawString(M, H - 39 * mm, "How the ESP32 runs the pumps until EC and pH reach their target,")
        c.drawString(M, H - 44.5 * mm, "then stops and keeps checking.  Source: firmware/Full_code/Full_code.ino")
    else:
        c.drawString(M, H - 9 * mm, "Hydro · Pump Modes")
        c.setFillColor(GOOD); c.drawRightString(W - M, H - 9 * mm, "Pump control")
    c.setFillColor(MUTED); c.setFont("Sans", 7.2)
    c.setStrokeColor(LINE); c.setLineWidth(0.6); c.line(M, 11 * mm, W - M, 11 * mm)
    c.drawString(M, 7.5 * mm, "Values from Full_code.ino (commit 915f2fd), 22 Dec 2026")
    c.drawRightString(W - M, 7.5 * mm, f"Page {doc.page}")
    c.restoreState()


def build(out):
    cw = W - 2 * M
    doc = BaseDocTemplate(out, pagesize=A4, title="Pump Modes", author="Hydro",
                          leftMargin=M, rightMargin=M, topMargin=M, bottomMargin=16 * mm)
    f1 = Frame(M, 16 * mm, cw, H - 58 * mm - 6 * mm - 16 * mm, id="f1", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    f2 = Frame(M, 16 * mm, cw, H - 16 * mm - 14 * mm, id="f2", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate("first", [f1], onPage=page_bg, autoNextPageTemplate="rest"),
                          PageTemplate("rest", [f2], onPage=page_bg)])
    s = []

    # ---- target
    s.append(Paragraph("THE TARGET", sec))
    s.append(Paragraph("What “target reached” means", h2))
    s.append(Paragraph("The target counts as reached only when <b>both</b> readings are inside their range "
                       "<b>at the same time</b>, for 3 readings in a row (about 6 s, one reading every 2 s).", body))
    stat = ParagraphStyle("st", parent=cell, fontName="Sans-B", fontSize=17, leading=21, textColor=INK)
    lab = ParagraphStyle("lb", parent=cell, fontSize=7.4, leading=10, textColor=MUTED)
    t = Table([[Paragraph("EC (NUTRIENT STRENGTH)", lab), Paragraph("pH (ACIDITY)", lab), Paragraph("AIR TEMPERATURE", lab)],
               [Paragraph("1.2 – 1.8 <font size=9 name=Sans color='#787774'>mS/cm</font>", stat),
                Paragraph("5.5 – 6.5", stat),
                Paragraph("25 – 36 <font size=9 name=Sans color='#787774'>°C</font>", stat)],
               [Paragraph(code("EC_MIN") + " / " + code("EC_MAX"), lab),
                Paragraph(code("PH_MIN") + " / " + code("PH_MAX"), lab),
                Paragraph("Shown on the dashboard only; no pump acts on it", lab)]],
              colWidths=[cw / 3] * 3)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CARD), ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                           ("LINEAFTER", (0, 0), (1, -1), 0.6, LINE), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                           ("BACKGROUND", (2, 0), (2, -1), HexColor("#fbfaf8"))]))
    s += [t, Spacer(1, 4 * mm)]

    # ---- modes
    s.append(Paragraph("THE THREE MODES", sec))
    s.append(Paragraph("Auto, Hold and Manual", h2))
    s.append(Paragraph("The dashboard's <b>Pump mode</b> tile shows which one is active: "
                       "<b>Auto</b>, <b>Hold · target reached</b> or <b>Manual</b> (from the ESP32's "
                       + code("pump_auto") + " and " + code("pump_hold") + " fields).", body))
    s += [ModeCards(cw), Spacer(1, 4 * mm)]

    s.append(Box([Paragraph("<b>Why the sampling pump runs before every judgement.</b> With the water still, "
                            "the pH probe reads about 1 pH too low (pump current and ground). So readings only count "
                            "once the sampling pump has run for 20 s (" + code("SETTLE_MS") + "). In HOLD the sampling "
                            "pump is off, so HOLD does not watch the readings; it wakes up every 5 min, runs the "
                            "sampling pump and judges again. The " + code("ph_valid") + " field is true only for "
                            "readings taken this way.", ParagraphStyle("cl", parent=body, fontSize=8.8, leading=12.6, spaceAfter=0))],
                 cw, fill=BLUE_BG, bar=BLUE, pad=3.5 * mm))

    s.append(Spacer(1, 3 * mm))
    s.append(Box([Paragraph("<b>Check this.</b> The code only decides whether Pump A and B run, not which way to "
                            "correct: they behave the same whether EC or pH is too high or too low. If A and B can only "
                            "move the reading one way (for example, only add nutrient), the system can bring a low EC up "
                            "but can't bring a high EC or high pH down, and the pumps would keep running.",
                            ParagraphStyle("cw", parent=body, fontSize=8.8, leading=12.6, spaceAfter=0))],
                 cw, fill=WARN_BG, bar=WARN, pad=3.5 * mm))
    # ---- page 2: flow
    s.append(PageBreak())
    s.append(Paragraph("FLOW", sec))
    s.append(Paragraph("One cycle, from boot to HOLD and back", h2))
    s += [Flow(cw), Spacer(1, 3 * mm)]

    # ---- safety
    s.append(Paragraph("SAFETY RULES", sec))
    s.append(Paragraph("These apply in every mode", h2))
    s += bullets([
        "<b>Tank low:</b> once the tank is calibrated, 3 readings in a row under 20 % stop <b>all</b> pumps, "
        "even in Manual (dry-run protection).",
        "<b>Bad pH or EC reading:</b> Pump A and B turn off at once.",
        "<b>EC dropout:</b> a single EC reading that falls to 0 is replaced by the last good value for up to "
        "20 s (" + code("EC_HOLD_MS") + "), so one glitch can't start the pumps.",
        "<b>3-in-a-row rule:</b> starting and stopping Pump A/B both need 3 matching readings, so noise "
        "around the edge of a range doesn't make the relays chatter.",
    ])

    # ---- settings table
    s.append(Paragraph("SETTINGS", sec))
    s.append(Paragraph("Where to change the numbers", h2))
    s.append(Paragraph("All in " + code("firmware/Full_code/Full_code.ino") + " (lines 70–85). "
                       "Edit, then flash the ESP32 again.", body))
    rows = [["Setting", "Value", "What it does"],
            ["EC_MIN / EC_MAX", "1.2 / 1.8 mS/cm", "EC target range"],
            ["PH_MIN / PH_MAX", "5.5 / 6.5", "pH target range"],
            ["PUMP_CONFIRM", "3 readings", "Readings in a row (2 s each) before Pump A/B switch"],
            ["SETTLE_MS", "20 s", "Readings count only this long after the sampling pump starts"],
            ["CHECK_INTERVAL", "5 min", "How often HOLD wakes up to re-check"],
            ["EC_HOLD_MS", "20 s", "How long an EC dropout uses the last good value"],
            ["SAMPLE_START_DELAY", "30 s", "Wait after boot before the sampling pump starts"],
            ["PUMP_START_DELAY", "60 s", "Wait after boot before Pump A/B auto control starts"],
            ["LOW_LEVEL_PCT", "20 %", "Tank-low alarm level"]]
    data = [[Paragraph(r[0], cellb if i == 0 else ParagraphStyle("m", parent=cell, fontName="Mono", fontSize=7.8)),
             Paragraph(r[1], cellb if i == 0 else cell), Paragraph(r[2], cellb if i == 0 else cell)]
            for i, r in enumerate(rows)]
    tb = Table(data, colWidths=[44 * mm, 30 * mm, cw - 74 * mm], repeatRows=1)
    tb.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HexColor("#f1f0eb")), ("BACKGROUND", (0, 1), (-1, -1), CARD),
                            ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LINEBELOW", (0, 0), (-1, -1), 0.4, HexColor("#eaeaea")),
                            ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    s.append(tb)

    # ---- commands
    s.append(Paragraph("COMMANDS", sec))
    s.append(Paragraph("Serial commands (115200 baud, Newline): "
                       + code("pumpaon") + code("pumpaoff") + code("pumpbon") + code("pumpboff")
                       + " switch to Manual · " + code("sampleon") + code("sampleoff") + " sampling pump · "
                       + code("pumpauto") + " back to Auto and check at once · " + code("status") + " print state.", body))

    doc.build(s)


if __name__ == "__main__":
    from pathlib import Path
    build(sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent / "Pump_Modes_Guide.pdf"))
