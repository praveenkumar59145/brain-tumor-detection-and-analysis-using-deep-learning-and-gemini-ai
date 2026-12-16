from datetime import datetime, timezone
from html import escape
from io import BytesIO
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    CondPageBreak,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#183650")
NAVY_DARK = colors.HexColor("#102A40")
BLUE = colors.HexColor("#39799D")
PALE_BLUE = colors.HexColor("#EAF3F8")
PALEST_BLUE = colors.HexColor("#F5F9FC")
LINE = colors.HexColor("#D7E3EB")
TEXT = colors.HexColor("#293946")
MUTED = colors.HexColor("#637887")
GREEN = colors.HexColor("#47745E")
PALE_GREEN = colors.HexColor("#EAF3ED")
AMBER = colors.HexColor("#9A6533")
PALE_AMBER = colors.HexColor("#F8F0E4")
PURPLE = colors.HexColor("#6E668B")
PALE_PURPLE = colors.HexColor("#F0EEF6")
WHITE = colors.white

FONT = "Helvetica"
FONT_BOLD = "Helvetica-Bold"


def _register_fonts() -> None:
    global FONT, FONT_BOLD

    fonts_dir = Path(__import__("reportlab").__file__).resolve().parent / "fonts"
    regular_font = fonts_dir / "Vera.ttf"
    bold_font = fonts_dir / "VeraBd.ttf"
    if not regular_font.is_file() or not bold_font.is_file():
        return

    FONT = "NeuroScanVera"
    FONT_BOLD = "NeuroScanVera-Bold"
    registered = pdfmetrics.getRegisteredFontNames()
    if FONT not in registered:
        pdfmetrics.registerFont(TTFont(FONT, str(regular_font)))
    if FONT_BOLD not in registered:
        pdfmetrics.registerFont(TTFont(FONT_BOLD, str(bold_font)))
    pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=FONT_BOLD, italic=FONT, boldItalic=FONT_BOLD)


def _display(value: object | None) -> str:
    if value is None:
        return "Not provided"
    text = str(value).strip()
    return text if text else "Not provided"


def _paragraph_text(value: object | None) -> str:
    text = escape(_display(value), quote=False)
    return text.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br/>")


def _styles() -> dict[str, ParagraphStyle]:
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            fontName=FONT_BOLD,
            fontSize=23,
            leading=28,
            textColor=NAVY_DARK,
            spaceAfter=4,
        ),
        "subtitle": ParagraphStyle(
            "ReportSubtitle",
            fontName=FONT,
            fontSize=10,
            leading=15,
            textColor=MUTED,
            spaceAfter=12,
        ),
        "brand": ParagraphStyle(
            "ReportBrand",
            fontName=FONT_BOLD,
            fontSize=7.5,
            leading=10,
            textColor=BLUE,
            alignment=TA_CENTER,
        ),
        "section_number": ParagraphStyle(
            "SectionNumber",
            fontName=FONT_BOLD,
            fontSize=8,
            leading=10,
            textColor=WHITE,
            alignment=TA_CENTER,
        ),
        "section_title": ParagraphStyle(
            "SectionTitle",
            fontName=FONT_BOLD,
            fontSize=9,
            leading=11,
            textColor=NAVY,
            spaceAfter=0,
        ),
        "metadata_label": ParagraphStyle(
            "MetadataLabel",
            fontName=FONT_BOLD,
            fontSize=7,
            leading=9,
            textColor=MUTED,
        ),
        "metadata_value": ParagraphStyle(
            "MetadataValue",
            fontName=FONT,
            fontSize=8.5,
            leading=12,
            textColor=TEXT,
        ),
        "summary_label": ParagraphStyle(
            "SummaryLabel",
            fontName=FONT_BOLD,
            fontSize=7,
            leading=9,
            textColor=MUTED,
        ),
        "summary_value": ParagraphStyle(
            "SummaryValue",
            fontName=FONT_BOLD,
            fontSize=10,
            leading=14,
            textColor=NAVY_DARK,
        ),
        "status_yes": ParagraphStyle(
            "StatusYes",
            fontName=FONT_BOLD,
            fontSize=10,
            leading=14,
            textColor=AMBER,
        ),
        "status_no": ParagraphStyle(
            "StatusNo",
            fontName=FONT_BOLD,
            fontSize=10,
            leading=14,
            textColor=GREEN,
        ),
        "status_uncertain": ParagraphStyle(
            "StatusUncertain",
            fontName=FONT_BOLD,
            fontSize=10,
            leading=14,
            textColor=PURPLE,
        ),
        "status_other": ParagraphStyle(
            "StatusOther",
            fontName=FONT_BOLD,
            fontSize=10,
            leading=14,
            textColor=NAVY,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            fontName=FONT,
            fontSize=9,
            leading=14,
            textColor=TEXT,
            splitLongWords=1,
            spaceAfter=2,
        ),
        "body_small": ParagraphStyle(
            "ReportBodySmall",
            fontName=FONT,
            fontSize=8,
            leading=12,
            textColor=MUTED,
            splitLongWords=1,
        ),
        "disclaimer": ParagraphStyle(
            "ReportDisclaimer",
            fontName=FONT,
            fontSize=8.5,
            leading=13,
            textColor=NAVY_DARK,
            splitLongWords=1,
        ),
    }


def _section_heading(number: int, title: str, width: float, styles: dict[str, ParagraphStyle]) -> Table:
    heading = Table(
        [[
            Paragraph(f"{number:02d}", styles["section_number"]),
            Paragraph(escape(title, quote=False), styles["section_title"]),
        ]],
        colWidths=[0.48 * inch, width - 0.48 * inch],
    )
    heading.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, 0), NAVY),
                ("BACKGROUND", (1, 0), (1, 0), PALE_BLUE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (0, 0), 8),
                ("RIGHTPADDING", (0, 0), (0, 0), 8),
                ("LEFTPADDING", (1, 0), (1, 0), 11),
                ("RIGHTPADDING", (1, 0), (1, 0), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, -1), 0.6, LINE),
            ]
        )
    )
    return heading


def _draw_page(canvas, document, generated_at: str) -> None:
    canvas.saveState()
    page_width, page_height = A4
    left = document.leftMargin
    right = page_width - document.rightMargin

    canvas.setFillColor(NAVY_DARK)
    canvas.rect(0, page_height - 0.16 * inch, page_width, 0.16 * inch, stroke=0, fill=1)
    canvas.setFillColor(NAVY)
    canvas.setFont(FONT_BOLD, 8)
    canvas.drawString(left, page_height - 0.43 * inch, "NEUROSCAN")
    canvas.setFillColor(BLUE)
    canvas.setFont(FONT_BOLD, 7)
    canvas.drawRightString(right, page_height - 0.43 * inch, "ACADEMIC PROTOTYPE")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(left, page_height - 0.57 * inch, right, page_height - 0.57 * inch)

    canvas.setStrokeColor(LINE)
    canvas.line(left, 0.62 * inch, right, 0.62 * inch)
    canvas.setFillColor(MUTED)
    canvas.setFont(FONT, 6.5)
    canvas.drawString(left, 0.42 * inch, "NeuroScan | Brain MRI Analysis")
    canvas.drawRightString(right, 0.42 * inch, f"Generated {generated_at} | Page {canvas.getPageNumber()}")
    canvas.restoreState()


def create_pdf_report(scan, image_path: str | Path | None = None) -> BytesIO:
    """Create a structured A4 report from the saved scan and analysis fields."""
    _register_fonts()
    styles = _styles()
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=0.68 * inch,
        rightMargin=0.68 * inch,
        topMargin=0.82 * inch,
        bottomMargin=0.82 * inch,
        title="Brain MRI Analysis - AI-Assisted Medical Analysis Report",
        author="NeuroScan Academic Prototype",
        subject="AI-assisted brain MRI observations",
    )
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    report = getattr(scan, "report", None)

    def report_value(name: str) -> str:
        return _display(getattr(report, name, None))
    story = [
        Paragraph("Brain MRI Analysis", styles["title"]),
        Paragraph("AI-Assisted Medical Analysis Report", styles["subtitle"]),
    ]

    brand = Table(
        [[Paragraph("NEUROSCAN  ·  ACADEMIC PROTOTYPE", styles["brand"])]],
        colWidths=[document.width],
    )
    brand.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.extend([brand, Spacer(1, 15)])

    story.extend(
        [
            CondPageBreak(0.72 * inch),
            _section_heading(1, "SCAN INFORMATION", document.width, styles),
            Spacer(1, 7),
        ]
    )
    metadata_rows = [
        (
            Paragraph("SCAN REFERENCE ID", styles["metadata_label"]),
            Paragraph(_paragraph_text(getattr(scan, "id", None)), styles["metadata_value"]),
        ),
        (
            Paragraph("UPLOADED MRI FILENAME", styles["metadata_label"]),
            Paragraph(_paragraph_text(getattr(scan, "original_filename", None)), styles["metadata_value"]),
        ),
        (
            Paragraph("ANALYSIS DATE AND TIME", styles["metadata_label"]),
            Paragraph(_paragraph_text(getattr(scan, "created_at", None).strftime("%Y-%m-%d %H:%M UTC") if getattr(scan, "created_at", None) else None), styles["metadata_value"]),
        ),
    ]
    image_width = getattr(scan, "image_width", None)
    image_height = getattr(scan, "image_height", None)
    if image_width and image_height:
        metadata_rows.append(
            (
                Paragraph("IMAGE DIMENSIONS", styles["metadata_label"]),
                Paragraph(_paragraph_text(f"{image_width} × {image_height} pixels"), styles["metadata_value"]),
            )
        )
    metadata = Table(metadata_rows, colWidths=[1.68 * inch, document.width - 1.68 * inch])
    metadata.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), PALEST_BLUE),
                ("BACKGROUND", (1, 0), (1, -1), WHITE),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.35, LINE),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.extend([metadata, Spacer(1, 15), CondPageBreak(0.72 * inch)])

    status = report_value("tumor_detected")
    status_key = status.casefold()
    status_style = (
        styles["status_yes"] if status_key == "yes"
        else styles["status_no"] if status_key == "no"
        else styles["status_uncertain"] if status_key == "uncertain"
        else styles["status_other"]
    )
    summary_rows = [
        [
            Paragraph("AI-GENERATED INDICATION", styles["summary_label"]),
            Paragraph("PREDICTION RESULT", styles["summary_label"]),
            Paragraph("POSSIBLE FINDING", styles["summary_label"]),
        ],
        [
            Paragraph(_paragraph_text(status), status_style),
            Paragraph(_paragraph_text(status), status_style),
            Paragraph(_paragraph_text(report_value("possible_tumor_type")), styles["summary_value"]),
        ],
    ]
    confidence_score = getattr(report, "confidence_score", None)
    if confidence_score is not None and str(confidence_score).strip():
        summary_rows.append(
            [
                Paragraph("CONFIDENCE SCORE", styles["summary_label"]),
                Paragraph(_paragraph_text(confidence_score), styles["summary_value"]),
                Paragraph("", styles["summary_value"]),
            ]
        )
    summary = Table(summary_rows, colWidths=[document.width / 3] * 3)
    summary.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PALE_BLUE),
                ("BACKGROUND", (0, 1), (-1, -1), PALEST_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.7, LINE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
                ("TOPPADDING", (0, 1), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 10),
            ]
        )
    )
    story.extend(
        [
            _section_heading(2, "AI ANALYSIS SUMMARY", document.width, styles),
            Spacer(1, 7),
            summary,
            Spacer(1, 15),
            CondPageBreak(0.72 * inch),
            _section_heading(3, "MRI IMAGE", document.width, styles),
            Spacer(1, 7),
        ]
    )

    resolved_image = Path(image_path) if image_path is not None else None
    if resolved_image is not None and resolved_image.is_file():
        reader = ImageReader(str(resolved_image))
        source_width, source_height = reader.getSize()
        max_width = document.width
        max_height = 4.15 * inch
        scale = min(max_width / source_width, max_height / source_height)
        mri_image = Image(
            str(resolved_image),
            width=source_width * scale,
            height=source_height * scale,
            hAlign="CENTER",
        )
        mri_image.hAlign = "CENTER"
        story.append(mri_image)
    else:
        story.append(
            Paragraph(
                "The uploaded MRI image is not available in the report storage location.",
                styles["body_small"],
            )
        )

    story.extend(
        [
            Spacer(1, 14),
            CondPageBreak(0.72 * inch),
            _section_heading(4, "RADIOLOGICAL OBSERVATIONS", document.width, styles),
            Spacer(1, 7),
            Paragraph(_paragraph_text(report_value("observations")), styles["body"]),
            Spacer(1, 12),
            CondPageBreak(0.72 * inch),
            _section_heading(5, "CONFIDENCE & UNCERTAINTY", document.width, styles),
            Spacer(1, 7),
            Paragraph(_paragraph_text(report_value("confidence_or_uncertainty")), styles["body"]),
            Spacer(1, 12),
            CondPageBreak(0.72 * inch),
            _section_heading(6, "CLINICAL RECOMMENDATION", document.width, styles),
            Spacer(1, 7),
            Paragraph(_paragraph_text(report_value("recommendation")), styles["body"]),
            Spacer(1, 12),
            CondPageBreak(0.85 * inch),
            _section_heading(7, "IMPORTANT MEDICAL DISCLAIMER", document.width, styles),
            Spacer(1, 7),
        ]
    )

    disclaimer_rows = []
    saved_disclaimer = getattr(report, "disclaimer", None)
    if saved_disclaimer is not None and str(saved_disclaimer).strip():
        disclaimer_rows.append([Paragraph(_paragraph_text(saved_disclaimer), styles["disclaimer"])])
    disclaimer_rows.extend(
        [
            [Paragraph("This is an academic prototype and is not clinically validated.", styles["disclaimer"])],
            [Paragraph("This AI-assisted output is not a medical diagnosis and must not guide treatment decisions.", styles["disclaimer"])],
            [Paragraph("Professional evaluation by a qualified radiologist or clinician is required.", styles["disclaimer"])],
        ]
    )
    disclaimer = Table(disclaimer_rows, colWidths=[document.width])
    disclaimer.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE_BLUE),
                ("BOX", (0, 0), (-1, -1), 0.7, LINE),
                ("LINEBELOW", (0, 0), (-1, -2), 0.35, LINE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 11),
                ("RIGHTPADDING", (0, 0), (-1, -1), 11),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(disclaimer)

    def draw_page(canvas, doc):
        _draw_page(canvas, doc, generated_at)

    document.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    output.seek(0)
    return output
