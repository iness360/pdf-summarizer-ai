"""
utils/pdf_extractor.py — Extraction intelligente de texte depuis un PDF
Utilise PyMuPDF avec détection de structure (titres, colonnes, pages).
"""

import re
import fitz  # PyMuPDF


# ── Patterns pour détecter les titres/chapitres ──
HEADING_PATTERNS = [
    r"^(Chapter|Chapitre|CHAPTER)\s+\d+",
    r"^(Section|SECTION)\s+[\d\.]+",
    r"^\d+\.\s+[A-Z][^\n]{3,60}$",
    r"^\d+\.\d+\s+[A-Z][^\n]{3,60}$",
    r"^[A-Z][A-Z\s]{4,50}$",           # ALL CAPS TITLE
    r"^(Introduction|Conclusion|Abstract|Summary|References|Bibliography)",
]

HEADING_REGEX = re.compile("|".join(HEADING_PATTERNS), re.IGNORECASE | re.MULTILINE)


def is_heading(line: str) -> bool:
    """Détecte si une ligne est un titre ou en-tête de section."""
    line = line.strip()
    if not line or len(line) > 120:
        return False
    return bool(HEADING_REGEX.match(line))


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extrait le texte complet du PDF page par page.
    Retourne un texte structuré avec marqueurs de pages.

    Args:
        file_path: Chemin vers le fichier PDF.

    Returns:
        Texte nettoyé avec séparateurs de pages.
    """
    try:
        doc = fitz.open(file_path)
    except Exception as e:
        raise ValueError(f"Impossible d'ouvrir le PDF : {e}")

    all_pages = []

    for page_num in range(len(doc)):
        try:
            page = doc[page_num]

            # Utiliser "blocks" pour une meilleure gestion des colonnes
            blocks = page.get_text("blocks")

            # Trier les blocs par position verticale puis horizontale
            # (gère les layouts multi-colonnes)
            blocks = sorted(blocks, key=lambda b: (round(b[1] / 20), b[0]))

            page_lines = []
            for block in blocks:
                if block[6] != 0:  # Ignorer les blocs image (type != 0)
                    continue
                block_text = block[4].strip()
                if block_text:
                    page_lines.append(block_text)

            page_text = "\n".join(page_lines)

            if page_text.strip():
                # Marquer clairement chaque page
                all_pages.append(f"[PAGE {page_num + 1}]\n{page_text}")

        except Exception:
            continue

    doc.close()

    raw_text = "\n\n".join(all_pages)
    return clean_text(raw_text)


def extract_pages_separately(file_path: str):
    """
    Extrait le texte page par page et retourne une liste de dicts.
    Utilisé par le summarizer pour garder les références exactes.

    Returns:
        List[dict]: [{"page": int, "text": str, "has_heading": bool}]
    """
    try:
        doc = fitz.open(file_path)
    except Exception as e:
        raise ValueError(f"Impossible d'ouvrir le PDF : {e}")

    pages = []

    for page_num in range(len(doc)):
        try:
            page = doc[page_num]
            blocks = page.get_text("blocks")
            blocks = sorted(blocks, key=lambda b: (round(b[1] / 20), b[0]))

            page_lines = []
            for block in blocks:
                if block[6] != 0:
                    continue
                block_text = block[4].strip()
                if block_text:
                    page_lines.append(block_text)

            page_text = clean_text("\n".join(page_lines))

            if page_text.strip():
                # Détecter si la page contient un titre/chapitre
                has_heading = any(is_heading(line) for line in page_text.split("\n"))
                pages.append({
                    "page": page_num + 1,
                    "text": page_text,
                    "has_heading": has_heading,
                })

        except Exception:
            continue

    doc.close()
    return pages


def clean_text(text: str) -> str:
    """Nettoie le texte extrait."""
    # Supprimer caractères de contrôle
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    text = text.replace("\t", " ")

    # Réduire espaces multiples (sauf sauts de ligne)
    text = re.sub(r" {2,}", " ", text)

    # Nettoyer chaque ligne
    lines = [line.strip() for line in text.split("\n")]

    # Supprimer les lignes qui sont juste des numéros de page ou en-têtes répétitifs
    filtered = []
    for line in lines:
        # Ignorer lignes très courtes isolées (numéros de page, tirets seuls)
        if re.match(r"^\d{1,3}$", line.strip()):
            continue
        if re.match(r"^[-–—=_]{3,}$", line.strip()):
            continue
        filtered.append(line)

    # Supprimer lignes vides consécutives (max 2)
    cleaned = []
    blank_count = 0
    for line in filtered:
        if line == "":
            blank_count += 1
            if blank_count <= 2:
                cleaned.append(line)
        else:
            blank_count = 0
            cleaned.append(line)

    return "\n".join(cleaned).strip()
