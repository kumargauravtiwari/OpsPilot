"""Generate a downloadable PDF interview guide from the project Markdown file."""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer

ROOT = Path(__file__).resolve().parents[1]
MARKDOWN = ROOT / "INTERVIEW_GUIDE.md"
OUTPUT = ROOT / "OpsPilot_Interview_Guide.pdf"


def header_footer(canvas, document) -> None:
    canvas.saveState()
    width, height = A4
    canvas.setFillColor(colors.HexColor("#142033"))
    canvas.rect(0, height - 34, width, 34, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(36, height - 22, "OpsPilot | Interview Implementation Guide")
    canvas.setStrokeColor(colors.HexColor("#DDE4EC"))
    canvas.line(36, 28, width - 36, 28)
    canvas.setFillColor(colors.HexColor("#667188"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(36, 16, "https://github.com/kumargauravtiwari/OpsPilot")
    canvas.drawRightString(width - 36, 16, f"Page {document.page}")
    canvas.restoreState()


def markdown_to_pdf() -> Path:
    styles = getSampleStyleSheet()
    title = ParagraphStyle(
        "OpsTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=25,
        leading=30,
        textColor=colors.HexColor("#15263A"),
        spaceAfter=16,
    )
    h1 = ParagraphStyle(
        "OpsH1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=colors.HexColor("#1F6F55"),
        spaceBefore=16,
        spaceAfter=8,
    )
    h2 = ParagraphStyle(
        "OpsH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#25364A"),
        spaceBefore=10,
        spaceAfter=6,
    )
    body = ParagraphStyle(
        "OpsBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#354152"),
        alignment=TA_LEFT,
        spaceAfter=6,
    )
    bullet = ParagraphStyle(
        "OpsBullet",
        parent=body,
        leftIndent=14,
        firstLineIndent=-8,
        bulletIndent=2,
        spaceAfter=3,
    )
    code = ParagraphStyle(
        "OpsCode",
        parent=styles["Code"],
        fontName="Courier",
        fontSize=7,
        leading=9,
        textColor=colors.HexColor("#263747"),
        backColor=colors.HexColor("#F3F6F8"),
        borderColor=colors.HexColor("#DDE4EC"),
        borderWidth=0.5,
        borderPadding=7,
        spaceBefore=4,
        spaceAfter=8,
    )

    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=50,
        bottomMargin=42,
        title="OpsPilot Interview Implementation Guide",
        author="OpsPilot",
    )

    story = []
    lines = MARKDOWN.read_text(encoding="utf-8").splitlines()
    in_code = False
    code_lines: list[str] = []

    def escape(text: str) -> str:
        return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def inline(text: str) -> str:
        import re

        text = escape(text)
        text = re.sub(r"`([^`]+)`", r"<font name='Courier' color='#245B73'>\1</font>", text)
        text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"<link href='\2'><u>\1</u></link>", text)
        return text

    def flush_code() -> None:
        nonlocal code_lines
        if code_lines:
            story.append(Preformatted("\n".join(code_lines), code))
            code_lines = []

    for line in lines:
        if line.startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                in_code = True
                code_lines = []
            continue

        if in_code:
            code_lines.append(line)
            continue

        if not line.strip():
            continue
        if line == "---":
            story.append(Spacer(1, 8))
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline(line[2:].strip()), title))
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:].strip()), h1))
        elif line.startswith("### "):
            story.append(Paragraph(inline(line[4:].strip()), h2))
        elif line.startswith("- "):
            story.append(Paragraph(inline(line[2:].strip()), bullet, bulletText="•"))
        elif line.startswith("| "):
            continue
        else:
            story.append(Paragraph(inline(line.strip()), body))

    flush_code()

    document.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
    return OUTPUT


if __name__ == "__main__":
    generated = markdown_to_pdf()
    print(generated)
