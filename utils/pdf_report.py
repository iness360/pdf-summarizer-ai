"""
utils/pdf_report.py — Génération du rapport PDF avec ReportLab
Crée un PDF professionnel contenant les points résumés avec références.
"""

import os
from typing import Dict, List
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable,
    Table, TableStyle, PageBreak
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY


# ── Couleurs de la charte graphique ──
ORANGE      = colors.HexColor("#D4500A")
DARK        = colors.HexColor("#1A1A1A")
GRAY        = colors.HexColor("#6B6960")
LIGHT_GRAY  = colors.HexColor("#F5F4EF")
BORDER_GRAY = colors.HexColor("#E2E0D8")
BLUE_LIGHT  = colors.HexColor("#EEF3FF")


def build_styles():
    """Crée et retourne le dictionnaire de styles ReportLab."""
    base = getSampleStyleSheet()

    styles = {
        "title": ParagraphStyle(
            "Title",
            fontName="Helvetica-Bold",
            fontSize=22,
            textColor=DARK,
            spaceAfter=4,
            leading=28,
            alignment=TA_LEFT,
        ),
        "subtitle": ParagraphStyle(
            "Subtitle",
            fontName="Helvetica",
            fontSize=11,
            textColor=GRAY,
            spaceAfter=20,
            leading=16,
            alignment=TA_LEFT,
        ),
        "section_label": ParagraphStyle(
            "SectionLabel",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=ORANGE,
            spaceBefore=20,
            spaceAfter=6,
            leading=12,
            alignment=TA_LEFT,
        ),
        "point_title": ParagraphStyle(
            "PointTitle",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=DARK,
            spaceBefore=4,
            spaceAfter=6,
            leading=16,
        ),
        "point_body": ParagraphStyle(
            "PointBody",
            fontName="Helvetica",
            fontSize=10,
            textColor=DARK,
            spaceAfter=6,
            leading=16,
            alignment=TA_JUSTIFY,
        ),
        "page_ref": ParagraphStyle(
            "PageRef",
            fontName="Helvetica-Oblique",
            fontSize=8,
            textColor=GRAY,
            spaceAfter=14,
            leading=12,
        ),
        "short_summary": ParagraphStyle(
            "ShortSummary",
            fontName="Helvetica",
            fontSize=10,
            textColor=DARK,
            leading=16,
            alignment=TA_JUSTIFY,
        ),
        "keyword": ParagraphStyle(
            "Keyword",
            fontName="Helvetica",
            fontSize=9,
            textColor=DARK,
            leading=14,
        ),
        "footer": ParagraphStyle(
            "Footer",
            fontName="Helvetica",
            fontSize=8,
            textColor=GRAY,
            alignment=TA_CENTER,
        ),
    }
    return styles


def add_header_footer(canvas, doc):
    """Dessine l'en-tête et le pied de page sur chaque page."""
    canvas.saveState()
    w, h = A4

    # ── En-tête ──
    canvas.setFillColor(ORANGE)
    canvas.rect(2*cm, h - 1.5*cm, 0.4*cm, 0.8*cm, fill=1, stroke=0)
    canvas.setFillColor(DARK)
    canvas.setFont("Helvetica-Bold", 10)
    canvas.drawString(2.8*cm, h - 1.1*cm, "PDF Summarizer AI")
    canvas.setFillColor(GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(2.8*cm, h - 1.4*cm, "Résumé automatique par IA · facebook/bart-large-cnn")

    # Ligne en-tête
    canvas.setStrokeColor(BORDER_GRAY)
    canvas.setLineWidth(0.5)
    canvas.line(2*cm, h - 1.7*cm, w - 2*cm, h - 1.7*cm)

    # ── Pied de page ──
    canvas.line(2*cm, 1.5*cm, w - 2*cm, 1.5*cm)
    canvas.setFillColor(GRAY)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(2*cm, 1.1*cm, "Généré par PDF Summarizer AI")
    canvas.drawRightString(w - 2*cm, 1.1*cm, f"Page {doc.page}")

    canvas.restoreState()


def generate_pdf_report(summaries: Dict, output_path: str, filename: str = "document"):
    """
    Génère un rapport PDF complet depuis les résumés.

    Args:
        summaries: Dict retourné par generate_summaries()
        output_path: Chemin de sortie du fichier PDF
        filename: Nom du document source
    """
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=2*cm,
        rightMargin=2*cm,
        topMargin=2.5*cm,
        bottomMargin=2.5*cm,
    )

    styles = build_styles()
    story = []
    w = A4[0] - 4*cm  # Largeur utile

    # ══════════════════════════════════════════
    # PAGE DE TITRE
    # ══════════════════════════════════════════
    story.append(Spacer(1, 1*cm))
    story.append(Paragraph("Résumé Automatique", styles["title"]))
    story.append(Paragraph(f"Document : {filename}", styles["subtitle"]))

    # Bandeau stats
    points = summaries.get("points", [])
    keywords = summaries.get("keywords", [])
    stats_data = [
        [
            Paragraph(f"<b>{len(points)}</b><br/><font size=8 color='#6B6960'>Points clés</font>", styles["keyword"]),
            Paragraph(f"<b>{len(keywords)}</b><br/><font size=8 color='#6B6960'>Mots-clés</font>", styles["keyword"]),
            Paragraph("<b>BART-CNN</b><br/><font size=8 color='#6B6960'>Modèle IA</font>", styles["keyword"]),
        ]
    ]
    stats_table = Table(stats_data, colWidths=[w/3, w/3, w/3])
    stats_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GRAY),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
        ("TOPPADDING", (0, 0), (-1, -1), 10),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROUNDEDCORNERS", [4, 4, 4, 4]),
    ]))
    story.append(stats_table)
    story.append(Spacer(1, 0.5*cm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER_GRAY))
    story.append(Spacer(1, 0.3*cm))

    # ── Résumé global court ──
    story.append(Paragraph("APERÇU GLOBAL", styles["section_label"]))
    short = summaries.get("short", "")
    if short:
        # Boîte bleue
        summary_data = [[Paragraph(short, styles["short_summary"])]]
        summary_table = Table(summary_data, colWidths=[w])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), BLUE_LIGHT),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#C7D7F5")),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ("LEFTPADDING", (0, 0), (-1, -1), 14),
            ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ]))
        story.append(summary_table)

    story.append(PageBreak())

    # ══════════════════════════════════════════
    # POINTS DÉTAILLÉS
    # ══════════════════════════════════════════
    story.append(Paragraph("ANALYSE DÉTAILLÉE — POINTS CLÉS", styles["section_label"]))
    story.append(Spacer(1, 0.2*cm))

    for point in points:
        idx = point.get("index", "")
        title = point.get("title", "")
        summary = point.get("summary", "")
        page_ref = point.get("page_ref", "")

        # Numéro + titre dans un bandeau
        header_data = [[
            Paragraph(f"<font color='#ffffff'><b> {idx} </b></font>", styles["point_title"]),
            Paragraph(f"<b>{title}</b>", styles["point_title"]),
        ]]
        header_table = Table(header_data, colWidths=[0.7*cm, w - 0.7*cm])
        header_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), ORANGE),
            ("BACKGROUND", (1, 0), (1, 0), LIGHT_GRAY),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (0, 0), 6),
            ("LEFTPADDING", (1, 0), (1, 0), 10),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ]))
        story.append(header_table)

        # Corps du point
        body_data = [[Paragraph(summary, styles["point_body"])]]
        body_table = Table(body_data, colWidths=[w])
        body_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
            ("LEFTBORDERPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("LEFTPADDING", (0, 0), (-1, -1), 14),
            ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ]))
        story.append(body_table)

        # Référence de page
        story.append(Paragraph(
            f"  Source : {page_ref}",
            styles["page_ref"]
        ))

    # ══════════════════════════════════════════
    # MOTS-CLÉS
    # ══════════════════════════════════════════
    if keywords:
        story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER_GRAY))
        story.append(Paragraph("MOTS-CLÉS", styles["section_label"]))

        kw_cells = []
        row = []
        for i, kw in enumerate(keywords):
            cell = Paragraph(f"# {kw}", styles["keyword"])
            row.append(cell)
            if len(row) == 5:
                kw_cells.append(row)
                row = []
        if row:
            while len(row) < 5:
                row.append(Paragraph("", styles["keyword"]))
            kw_cells.append(row)

        kw_table = Table(kw_cells, colWidths=[w/5]*5)
        kw_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_GRAY),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER_GRAY),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ]))
        story.append(kw_table)

    # Build
    doc.build(story, onFirstPage=add_header_footer, onLaterPages=add_header_footer)
