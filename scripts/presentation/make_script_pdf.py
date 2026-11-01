"""Rehearsal handout for the first-stage presentation: each slide followed by
the text to speak on it.

Run from the repository root:
    python scripts/presentation/make_script_pdf.py

Reads the slides from MTP 1/presentation/mtp1_presentation.pdf and the spoken
text from presentation_script.md in the same folder (one "## Slide ..." section
per slide). Needs reportlab and pdftoppm.
"""
import re
import subprocess
import tempfile
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[2]
DECK = ROOT / "MTP 1" / "presentation" / "mtp1_presentation.pdf"
SCRIPT = ROOT / "MTP 1" / "presentation" / "presentation_script.md"
OUT = ROOT / "MTP 1" / "presentation" / "presentation_script.pdf"

FONTS = Path("/usr/share/fonts/truetype/liberation")
for name, file in [("Sans", "LiberationSans-Regular"), ("Sans-Bold", "LiberationSans-Bold"),
                   ("Sans-Italic", "LiberationSans-Italic"), ("Sans-BoldItalic", "LiberationSans-BoldItalic")]:
    pdfmetrics.registerFont(TTFont(name, FONTS / f"{file}.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Italic", boldItalic="Sans-BoldItalic")

NAVY, GREY = colors.HexColor("#0D264C"), colors.HexColor("#6b7280")
MARGIN = 20 * mm
WIDTH = A4[0] - 2 * MARGIN

HEAD = ParagraphStyle("head", fontName="Sans-Bold", fontSize=14, leading=18, textColor=NAVY)
TIME = ParagraphStyle("time", fontName="Sans", fontSize=10.5, leading=18, textColor=GREY, alignment=TA_RIGHT)
BODY = ParagraphStyle("body", fontName="Sans", fontSize=12, leading=17.5, spaceAfter=7)
NOTE = ParagraphStyle("note", fontName="Sans", fontSize=10, leading=14, textColor=GREY, spaceAfter=4)
TITLE = ParagraphStyle("title", fontName="Sans-Bold", fontSize=11, leading=14, textColor=GREY)


def sections():
    """(slide numbers, title, time, paragraphs) for each section of the script, and the closing notes."""
    parts = SCRIPT.read_text().split("\n---\n")
    out = []
    for sec in re.split(r"\n(?=## )", parts[1].strip()):
        head, _, text = sec.partition("\n")
        m = re.fullmatch(r"## Slides? ([\d and]+): (.*) \((\d+:\d+)\)", head)
        slides = [int(n) for n in re.findall(r"\d+", m.group(1))]
        out.append((slides, m.group(2), m.group(3), [p.strip() for p in text.strip().split("\n\n")]))
    notes = [line[2:] for line in parts[2].splitlines() if line.startswith("- ")]
    return out, notes


def cue(text):
    """Cues in square brackets are set in grey italics, since they are not spoken."""
    text = re.sub(r"\b(MTP|RQ) (\d)", "\\1\u00a0\\2", text)  # keep "MTP 2" on one line
    return re.sub(r"\[([^\]]*)\]", r'<font color="#6b7280"><i>[\1]</i></font>', text)


def slide_image(png, width):
    img = Image(str(png), width=width, height=width * 9 / 16)
    box = Table([[img]], colWidths=[width])
    box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, GREY), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
    return box


def footer(canvas, doc):
    canvas.setFont("Sans", 9)
    canvas.setFillColor(GREY)
    canvas.drawCentredString(A4[0] / 2, 11 * mm, str(doc.page))


def main():
    secs, notes = sections()
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdftoppm", "-r", "150", "-png", str(DECK), f"{tmp}/s"], check=True)
        pngs = sorted(Path(tmp).glob("s-*.png"))
        assert len(pngs) == max(n for s in secs for n in s[0]), "the script does not cover every slide"

        story = [Paragraph("Presentation script. Text in square brackets is a cue and is not spoken.", TITLE), Spacer(1, 5 * mm)]
        for i, (slides, title, time, paras) in enumerate(secs):
            if i:
                story.append(PageBreak())
            label = "Slide " + str(slides[0]) if len(slides) == 1 else "Slides " + " and ".join(map(str, slides))
            head = Table([[Paragraph(f"{label}: {title}", HEAD), Paragraph(f"about {time} min", TIME)]],
                         colWidths=[WIDTH - 32 * mm, 32 * mm])
            head.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                      ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
            story += [head, Spacer(1, 2 * mm)]
            if len(slides) == 1:
                story.append(slide_image(pngs[slides[0] - 1], WIDTH))
            else:
                w = (WIDTH - 4 * mm) / len(slides)
                row = Table([[slide_image(pngs[n - 1], w) for n in slides]], colWidths=[w + 4 * mm] * (len(slides) - 1) + [w])
                row.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                         ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
                story.append(row)
            story.append(Spacer(1, 6 * mm))
            story += [Paragraph(cue(p), BODY) for p in paras]

        story += [Spacer(1, 8 * mm), Paragraph("If you are running short of time", ParagraphStyle("nh", parent=NOTE, fontName="Sans-Bold"))]
        story += [Paragraph(n, NOTE, bulletText="•") for n in notes]

        doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=16 * mm,
                                bottomMargin=18 * mm, title="Presentation script", author="Puneet Deshwani")
        doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print("wrote", OUT.relative_to(ROOT), f"({doc.page} pages)")


if __name__ == "__main__":
    main()
