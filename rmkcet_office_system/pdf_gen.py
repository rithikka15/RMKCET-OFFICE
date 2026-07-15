"""
PDF generators for the RMKCET Office System:
  - Bonafide Certificate
  - Fee Receipt (main + optional miscellaneous)
  - Custom Report (single student detail sheet, or multi-student table)

All PDFs are built with reportlab so they can be generated instantly,
matching the office's existing formats.
"""
import os
import io
import re
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Table, TableStyle
from reportlab.lib import colors

from num2words_inr import rupees_in_words
import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "assets", "college_logo.png")

PAGE_W, PAGE_H = A4


def _clean(val):
    """Clean up Excel artifacts (stray \\r, _x000D_ escapes, None, float-ified
    whole numbers like phone/ID columns showing as '9840757011.0') for display."""
    if val is None:
        return ""
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    s = str(val)
    # Strip a trailing '.0' left over from numeric columns that pandas
    # upcast to float because of blank cells elsewhere in the column.
    if re.fullmatch(r"-?\d+\.0", s):
        s = s[:-2]
    s = s.replace("_x000D_", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _draw_letterhead(c, settings):
    """Draws the standard college letterhead used on both certificates and receipts."""
    top = PAGE_H - 15 * mm
    # Logo
    if os.path.exists(LOGO_PATH):
        try:
            c.drawImage(ImageReader(LOGO_PATH), 15 * mm, top - 20 * mm,
                        width=20 * mm, height=20 * mm, mask='auto',
                        preserveAspectRatio=True)
        except Exception:
            pass

    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(PAGE_W / 2, top - 3 * mm, settings.get("college_name", ""))
    c.setFont("Helvetica-Oblique", 9)
    c.drawCentredString(PAGE_W / 2, top - 8 * mm, settings.get("college_subtitle", ""))
    c.drawCentredString(PAGE_W / 2, top - 12.5 * mm, settings.get("college_accreditation", ""))
    c.setFont("Helvetica-Bold", 9)
    c.drawCentredString(PAGE_W / 2, top - 17 * mm, settings.get("college_address", ""))

    c.setLineWidth(1)
    c.line(15 * mm, top - 21 * mm, PAGE_W - 15 * mm, top - 21 * mm)
    return top - 21 * mm  # y-coordinate where the letterhead ends


# ---------------------------------------------------------------------------
# BONAFIDE CERTIFICATE
# ---------------------------------------------------------------------------

FEE_LABELS = [
    ("tuition", "Tuition Fees"),
    ("development", "Development Fees"),
    ("tp", "Training & Placement Fees"),
    ("hostel", "Hostel*"),
    ("breakfast_lunch", "Breakfast & Lunch Fees (Day Scholar)*"),
    ("materials_books", "Online Materials & Books"),
    ("transport", "Transport Fees*"),
]


def generate_bonafide(regno, ref_no, cert_date, academic_year, year_roman, purpose=""):
    """Returns PDF bytes for a bonafide certificate."""
    student = db.get_student(regno)
    if not student:
        raise ValueError(f"No student found with register number {regno}")
    settings = db.get_settings()
    fee_structure = db.get_fee_structure()
    fees = fee_structure.get(year_roman, {})

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = _draw_letterhead(c, settings)
    y -= 10 * mm

    # Ref no / date line
    c.setFont("Helvetica", 10)
    c.drawString(15 * mm, y, f"Ref No: {ref_no}")
    c.drawRightString(PAGE_W - 15 * mm, y, f"Date: {cert_date}")
    y -= 12 * mm

    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(PAGE_W / 2, y, "BONAFIDE CERTIFICATE")
    y -= 12 * mm

    name = _clean(student.get("NAME"))
    father = _clean(student.get("FATHERNAME"))
    branch = _clean(student.get("BRANCH"))
    degree = "B.E." if branch.startswith("BE") else ("B.TECH." if branch.startswith("B.TECH") else "")
    dept = branch.split("-", 1)[1] if "-" in branch else branch

    body = (
        f"This is to certify that <b>{name}</b>, ({regno}) D/O./S/O. {father} is a "
        f"bonafide student of our college studying in <b>{year_roman} Year - {dept}</b> "
        f"{degree} Degree Course in our college during the academic year {academic_year}."
    )
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import ParagraphStyle
    style = ParagraphStyle("body", fontName="Helvetica", fontSize=11, leading=16)
    p = Paragraph(body, style)
    w, h = p.wrap(PAGE_W - 30 * mm, 40 * mm)
    p.drawOn(c, 15 * mm, y - h)
    y -= (h + 8 * mm)

    c.setFont("Helvetica", 10)
    c.drawString(15 * mm, y, "Education Fee details are as follows:")
    y -= 8 * mm

    rows = [["Sl No", "Details of Fees", f"{year_roman} Year"]]
    total = 0
    for i, (key, label) in enumerate(FEE_LABELS, start=1):
        amt = fees.get(key, 0) or 0
        total += amt if not label.endswith("*") else 0  # totals below match sample (all summed; adjust if needed)
        rows.append([str(i), label, f"{amt:,.0f}" if amt else ""])
    total_all = sum(fees.get(k, 0) or 0 for k, _ in FEE_LABELS)
    rows.append(["", "Total", f"{total_all:,.0f}"])

    tbl = Table(rows, colWidths=[15 * mm, 110 * mm, 40 * mm])
    tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.75, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    tw, th = tbl.wrapOn(c, PAGE_W - 30 * mm, 100 * mm)
    tbl.drawOn(c, 15 * mm, y - th)
    y -= (th + 8 * mm)

    c.setFont("Helvetica-Oblique", 8)
    c.drawString(15 * mm, y, "* Subject to Revision")
    y -= 12 * mm

    c.setFont("Helvetica", 10)
    reason = purpose or "This certificate is issued to enable the student to apply for Education Loan."
    c.drawString(15 * mm, y, reason)
    y -= 25 * mm

    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(PAGE_W - 20 * mm, y, "PRINCIPAL")

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.read()


# ---------------------------------------------------------------------------
# FEE RECEIPT
# ---------------------------------------------------------------------------

MAIN_PARTICULARS = ["Tuition Fee", "Development Fee", "Training and Placement", "Caution Deposit"]
MISC_PARTICULARS = ["Breakfast & Lunch Fee", "Transport", "Online Materials and Books", "Hostel"]


def _draw_receipt_block(c, top_y, settings, receipt_no, receipt_date, mode_of_pymt,
                         student, degree_year, particulars, amounts, misc=False):
    """Draws one receipt block (main or misc) starting at top_y. Returns the y where it ends."""
    y = _draw_letterhead(c, settings)
    y -= 8 * mm

    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(PAGE_W / 2, y, "RECEIPT")
    y -= 10 * mm

    label_x = 15 * mm
    val_x = 40 * mm
    right_label_x = 115 * mm
    right_val_x = 150 * mm

    c.setFont("Helvetica", 10)
    c.drawString(label_x, y, "No.")
    c.drawString(val_x, y, str(receipt_no))
    c.drawString(right_label_x, y, "Date")
    c.drawString(right_val_x, y, str(receipt_date))
    y -= 6 * mm

    c.drawString(label_x, y, "Name")
    c.drawString(val_x, y, _clean(student.get("NAME")))
    c.drawString(right_label_x, y, "Mode of Pymt")
    c.drawString(right_val_x, y, mode_of_pymt)
    y -= 6 * mm

    c.drawString(label_x, y, "Reg. No.")
    c.drawString(val_x, y, str(student.get("Regno")))
    c.drawString(right_label_x, y, "Degree /YEAR")
    c.drawString(right_val_x, y, degree_year)
    y -= 6 * mm

    c.drawString(label_x, y, "Branch")
    c.drawString(val_x, y, _clean(student.get("BRANCH")))
    y -= 8 * mm

    rows = [["S. No.", "Particulars", "Amount (Rs.)"]]
    if misc:
        rows.append(["", "Miscellaneous (Optional)", ""])
    total = 0
    for i, particular in enumerate(particulars, start=1):
        amt = amounts.get(particular, 0) or 0
        total += amt
        rows.append([str(i), particular, f"{amt:,.0f}" if amt else ""])
    rows.append(["", "TOTAL:", f"{total:,.0f}"])

    tbl = Table(rows, colWidths=[15 * mm, 120 * mm, 30 * mm])
    style = [
        ("GRID", (0, 0), (-1, -1), 0.75, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if misc:
        style.append(("SPAN", (0, 1), (1, 1)))
        style.append(("FONTNAME", (0, 1), (-1, 1), "Helvetica-Oblique"))
    tbl.setStyle(TableStyle(style))
    tw, th = tbl.wrapOn(c, PAGE_W - 30 * mm, 100 * mm)
    tbl.drawOn(c, 15 * mm, y - th)
    y -= (th + 6 * mm)

    c.setFont("Helvetica", 9)
    words = rupees_in_words(total) if total else ""
    c.drawCentredString(PAGE_W / 2, y, f"Rupees in Words : {words}")
    y -= 15 * mm

    c.setFont("Helvetica-Oblique", 8)
    c.drawCentredString(PAGE_W / 2, y, "This is a system-generated receipt and does not require a signature")
    y -= 6 * mm
    return y


def generate_fee_receipt(regno, receipt_no, receipt_date, mode_of_pymt, degree_year,
                          main_amounts, misc_amounts=None):
    """
    main_amounts: dict like {"Tuition Fee": 125000, "Development Fee": 5000, ...}
    misc_amounts: dict like {"Transport": 34100, ...} - optional block, only printed if any value > 0
    """
    student = db.get_student(regno)
    if not student:
        raise ValueError(f"No student found with register number {regno}")
    settings = db.get_settings()

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)

    _draw_receipt_block(c, PAGE_H, settings, receipt_no, receipt_date, mode_of_pymt,
                         student, degree_year, MAIN_PARTICULARS, main_amounts, misc=False)

    if misc_amounts and any((v or 0) > 0 for v in misc_amounts.values()):
        c.showPage()
        _draw_receipt_block(c, PAGE_H, settings, receipt_no, receipt_date, mode_of_pymt,
                             student, degree_year, MISC_PARTICULARS, misc_amounts, misc=True)

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.read()


# ---------------------------------------------------------------------------
# CUSTOM REPORT (field-filter export)
# ---------------------------------------------------------------------------

def generate_custom_report_single(regno, fields):
    """Single-student detail sheet with only the chosen fields."""
    student = db.get_student(regno)
    if not student:
        raise ValueError(f"No student found with register number {regno}")
    settings = db.get_settings()

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = _draw_letterhead(c, settings)
    y -= 10 * mm

    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(PAGE_W / 2, y, "STUDENT DETAILS")
    y -= 12 * mm

    label_map = dict(db.get_columns())
    c.setFont("Helvetica", 10)
    for field in fields:
        label = label_map.get(field, field)
        value = _clean(student.get(field))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(15 * mm, y, f"{label}:")
        c.setFont("Helvetica", 10)
        c.drawString(70 * mm, y, value)
        y -= 8 * mm
        if y < 20 * mm:
            c.showPage()
            y = PAGE_H - 20 * mm

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.read()


def generate_custom_report_table(regnos, fields):
    """Multi-student table PDF with only the chosen fields (max ~6 recommended)."""
    settings = db.get_settings()
    label_map = dict(db.get_columns())

    from reportlab.lib.pagesizes import landscape
    page_size = landscape(A4) if len(fields) > 4 else A4
    pw, ph = page_size

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=page_size)

    def draw_header():
        top = ph - 15 * mm
        if os.path.exists(LOGO_PATH):
            try:
                c.drawImage(ImageReader(LOGO_PATH), 15 * mm, top - 18 * mm,
                            width=16 * mm, height=16 * mm, mask='auto',
                            preserveAspectRatio=True)
            except Exception:
                pass
        c.setFont("Helvetica-Bold", 13)
        c.drawCentredString(pw / 2, top - 2 * mm, settings.get("college_name", ""))
        c.setFont("Helvetica", 9)
        c.drawCentredString(pw / 2, top - 7 * mm, settings.get("college_address", ""))
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(pw / 2, top - 14 * mm, "STUDENT REPORT")
        return top - 19 * mm

    y = draw_header()

    col_count = len(fields)
    usable_w = pw - 30 * mm
    col_w = usable_w / col_count
    header_row = [label_map.get(f, f) for f in fields]

    rows = [header_row]
    for regno in regnos:
        student = db.get_student(regno)
        if not student:
            continue
        rows.append([_clean(student.get(f)) for f in fields])

    tbl = Table(rows, colWidths=[col_w] * col_count, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.Color(0.95, 0.95, 0.95)]),
    ]))

    # Table.split() only splits once (into what fits + remainder) - for large
    # student lists we need to keep splitting the remainder across further pages.
    avail_h = y - 15 * mm
    remaining = tbl
    first = True
    while remaining is not None:
        cy = y if first else draw_header()
        avail_h = cy - 15 * mm
        tw, th = remaining.wrap(usable_w, avail_h)
        if th <= avail_h:
            remaining.drawOn(c, 15 * mm, cy - th)
            remaining = None
        else:
            parts = remaining.split(usable_w, avail_h)
            if len(parts) <= 1:
                # Can't split further (e.g. a single row taller than a page) - draw what we have.
                remaining.drawOn(c, 15 * mm, cy - th)
                remaining = None
            else:
                fit, rest = parts[0], parts[1]
                fw, fh = fit.wrap(usable_w, avail_h)
                fit.drawOn(c, 15 * mm, cy - fh)
                remaining = rest
        if remaining is not None:
            c.showPage()
        first = False

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.read()
