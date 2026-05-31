"""
utils/summarizer.py — Pipeline de résumé hiérarchique document-entier
Architecture :
  1. Extraction page par page avec références
  2. Groupement en chunks sémantiques (~600 mots)
  3. Résumé BART de chaque chunk → points individuels
  4. Résumé global BART sur la concaténation des résumés intermédiaires
  5. Détection automatique de structure (chapitres/sections)

Modèle : facebook/bart-large-cnn
"""

import re
from typing import Dict, List, Optional
from transformers import pipeline

print("[Summarizer] Chargement du modele facebook/bart-large-cnn...")

summarizer_pipeline = pipeline(
    "summarization",
    model="facebook/bart-large-cnn",
    device=-1,
)

print("[Summarizer] Modele charge avec succes.")


# ════════════════════════════════════════════════
# SECTION DETECTION
# ════════════════════════════════════════════════

SECTION_PATTERNS = [
    re.compile(r"^(Chapter|Chapitre|CHAPTER)\s+(\d+)[:\s]+(.+)?$", re.IGNORECASE),
    re.compile(r"^(\d+)\.\s+([A-Z][^\n]{3,60})$"),
    re.compile(r"^(\d+\.\d+)\s+([A-Z][^\n]{3,60})$"),
    re.compile(r"^(Introduction|Conclusion|Abstract|Summary|References|Bibliography|Appendix)[\s:]*$", re.IGNORECASE),
    re.compile(r"^[A-Z][A-Z\s]{4,50}$"),
]


def detect_section_title(line: str) -> Optional[str]:
    """
    Retourne le titre de section si la ligne en est un, sinon None.
    """
    line = line.strip()
    if not line or len(line) > 120 or len(line) < 3:
        return None
    for pattern in SECTION_PATTERNS:
        if pattern.match(line):
            return line
    return None


def extract_sections(pages: List[Dict]) -> List[Dict]:
    """
    Regroupe les pages en sections logiques basées sur les titres détectés.

    Args:
        pages: Liste de dicts {"page": int, "text": str, "has_heading": bool}

    Returns:
        List[dict]: [{"title": str, "pages": List[int], "text": str}]
    """
    sections = []
    current_section = {"title": "Introduction", "pages": [], "text": ""}

    for page_data in pages:
        page_text = page_data["text"]
        page_num = page_data["page"]

        # Chercher un titre de section sur cette page
        found_title = None
        for line in page_text.split("\n")[:10]:  # Regarder les 10 premières lignes
            title = detect_section_title(line)
            if title:
                found_title = title
                break

        if found_title and current_section["text"].strip():
            # Sauvegarder la section courante et en démarrer une nouvelle
            sections.append(current_section)
            current_section = {
                "title": found_title,
                "pages": [page_num],
                "text": page_text,
            }
        else:
            # Ajouter à la section courante
            current_section["pages"].append(page_num)
            current_section["text"] += "\n\n" + page_text

    # Ajouter la dernière section
    if current_section["text"].strip():
        sections.append(current_section)

    return sections


# ════════════════════════════════════════════════
# CHUNKING
# ════════════════════════════════════════════════

def chunk_section(section: Dict, max_words: int = 600) -> List[Dict]:
    """
    Découpe une section en chunks de max_words mots.
    Chaque chunk garde la référence à la section et aux pages.

    Args:
        section: Dict avec title, pages, text
        max_words: Taille max en mots par chunk

    Returns:
        List[dict]: Chunks avec métadonnées
    """
    text = section["text"].strip()
    words = text.split()
    pages = section["pages"]

    if not words:
        return []

    chunks = []
    i = 0
    chunk_idx = 0

    while i < len(words):
        chunk_words = words[i : i + max_words]
        chunk_text = " ".join(chunk_words)

        # Référence de page approximative
        progress = i / max(len(words), 1)
        page_idx = min(int(progress * len(pages)), len(pages) - 1)
        page_ref_num = pages[page_idx] if pages else "?"

        chunks.append({
            "text": chunk_text,
            "section_title": section["title"],
            "page_ref": f"p. {page_ref_num}",
            "chunk_idx": chunk_idx,
        })
        i += max_words
        chunk_idx += 1

    return chunks


# ════════════════════════════════════════════════
# BART SUMMARIZATION
# ════════════════════════════════════════════════

def summarize_text(text: str, min_len: int = 40, max_len: int = 100) -> str:
    """
    Résume un texte avec BART. Gère les textes trop courts.

    Args:
        text: Texte à résumer
        min_len: Longueur minimale du résumé en tokens
        max_len: Longueur maximale du résumé en tokens

    Returns:
        Résumé généré ou texte tronqué si trop court
    """
    words = text.split()

    # Texte trop court pour BART → retourner tel quel
    if len(words) < 40:
        return text[:400]

    # Ajuster min/max selon la longueur du texte
    actual_max = min(max_len, max(min_len + 20, len(words) // 3))
    actual_min = min(min_len, actual_max - 10)

    try:
        result = summarizer_pipeline(
            text,
            min_length=actual_min,
            max_length=actual_max,
            do_sample=False,
            num_beams=2,               # Utiliser 2 faisceaux pour accélérer considérablement la génération
            truncation=True,           # BART coupe à 1024 tokens automatiquement
            no_repeat_ngram_size=3,
        )
        return result[0]["summary_text"]
    except Exception as e:
        # Fallback : retourner les premières phrases
        sentences = re.split(r"(?<=[.!?])\s+", text)
        return " ".join(sentences[:3])


def generate_global_summary(chunk_summaries: List[str]) -> str:
    """
    Étape 4 du pipeline hiérarchique :
    Génère un résumé global à partir de tous les résumés de chunks.

    Si la concaténation est trop longue pour BART, on la résume
    elle-même en plusieurs passes (récursif).

    Args:
        chunk_summaries: Liste des résumés individuels

    Returns:
        Résumé global représentatif de tout le document
    """
    if not chunk_summaries:
        return ""

    combined = " ".join(chunk_summaries)
    words = combined.split()

    # Si le texte combiné est gérable par BART (<= 700 mots)
    if len(words) <= 700:
        return summarize_text(combined, min_len=50, max_len=120)

    # Sinon : découper en groupes et résumer chaque groupe → puis résumer le tout
    group_size = 5
    group_summaries = []
    for i in range(0, len(chunk_summaries), group_size):
        group = " ".join(chunk_summaries[i : i + group_size])
        gs = summarize_text(group, min_len=40, max_len=100)
        group_summaries.append(gs)

    # Résumé final sur les résumés de groupes
    final_combined = " ".join(group_summaries)
    return summarize_text(final_combined, min_len=50, max_len=120)


# ════════════════════════════════════════════════
# KEYWORDS
# ════════════════════════════════════════════════

def extract_keywords(text: str, top_n: int = 12) -> List[str]:
    """
    Extrait les mots-clés sur le TEXTE ENTIER (pas juste les 5000 premiers chars).

    Args:
        text: Texte complet
        top_n: Nombre de mots-clés à retourner

    Returns:
        Liste de mots-clés triés par fréquence
    """
    stop_words = {
        # Anglais
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
        "for", "of", "with", "by", "from", "is", "was", "are", "were",
        "be", "been", "being", "have", "has", "had", "do", "does", "did",
        "will", "would", "could", "should", "may", "might", "shall",
        "that", "this", "these", "those", "it", "its", "they", "them",
        "we", "us", "our", "you", "your", "he", "she", "his", "her",
        "more", "also", "such", "each", "into", "their", "as", "not",
        "if", "all", "about", "can", "which", "other", "after", "then",
        "than", "when", "where", "what", "who", "how", "any", "been",
        # Français
        "le", "la", "les", "un", "une", "des", "et", "ou", "en", "au",
        "aux", "est", "sont", "de", "du", "se", "ce", "qui", "que", "pas",
        "dans", "sur", "par", "pour", "avec", "sans", "plus", "très",
        "bien", "tout", "même", "aussi", "alors", "donc", "mais", "car",
        "comme", "dont", "lors", "leur", "leurs", "cette", "cela", "elle",
        "nous", "vous", "ils", "elles", "être", "avoir", "faire",
    }

    # Analyser TOUT le texte (pas seulement les 5000 premiers chars)
    words = re.findall(r"\b[a-zA-ZÀ-ÿ]{4,}\b", text.lower())

    freq: Dict[str, int] = {}
    for word in words:
        if word not in stop_words:
            freq[word] = freq.get(word, 0) + 1

    sorted_kw = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    return [kw for kw, _ in sorted_kw[:top_n]]


# ════════════════════════════════════════════════
# POINT TITLE GENERATION
# ════════════════════════════════════════════════

def make_point_title(section_title: str, summary: str, index: int) -> str:
    """
    Génère le titre d'un point en prioritisant le titre de section détecté.
    Si pas de titre de section, extrait les premiers mots du résumé.
    """
    # Si on a un vrai titre de section, l'utiliser
    generic = {"Introduction", "Conclusion", "Abstract", "Summary"}
    if section_title and section_title not in generic:
        # Tronquer si trop long
        if len(section_title) > 70:
            return section_title[:67] + "…"
        return section_title

    # Sinon extraire depuis le résumé
    first_sentence = re.split(r"(?<=[.!?])\s+", summary.strip())[0]
    words = first_sentence.split()
    if len(words) > 9:
        return " ".join(words[:9]) + "…"
    return first_sentence or f"Point {index}"


# ════════════════════════════════════════════════
# MAIN PIPELINE
# ════════════════════════════════════════════════

def generate_summaries(text: str, pages: List[Dict] = None) -> Dict:
    """
    Pipeline hiérarchique complet :

    Étape 1 : Structuration par sections (si pages disponibles)
    Étape 2 : Chunking de chaque section (~600 mots/chunk)
    Étape 3 : Résumé BART de chaque chunk → point individuel
    Étape 4 : Résumé global sur tous les résumés intermédiaires
    Étape 5 : Extraction de mots-clés sur le texte ENTIER

    Args:
        text: Texte complet extrait du PDF (pour fallback et keywords)
        pages: Liste de dicts page par page (optionnel, pour structure)

    Returns:
        Dict avec points, global_summary, keywords, sections
    """
    if not text or len(text.strip()) < 50:
        raise ValueError("Texte trop court pour être résumé.")

    # ── Étape 1 : Structuration ──
    if pages:
        sections = extract_sections(pages)
    else:
        # Fallback : traiter le texte comme une seule section
        sections = [{"title": "Document", "pages": [1], "text": text}]

    # ── Étape 2 : Chunking de toutes les sections ──
    all_chunks = []
    for section in sections:
        if len(section["text"].strip()) < 30:
            continue
        chunks = chunk_section(section, max_words=600)
        all_chunks.extend(chunks)

    if not all_chunks:
        raise ValueError("Impossible de découper le document en chunks.")

    # Limiter à un maximum de 3 chunks pour garantir une exécution sous les 60 secondes
    max_chunks = 3
    if len(all_chunks) > max_chunks:
        selected_indices = {0, len(all_chunks) - 1}
        remaining_slots = max_chunks - len(selected_indices)
        if remaining_slots > 0:
            middle_len = len(all_chunks) - 2
            if middle_len > 0:
                step = (middle_len + 1) / (remaining_slots + 1)
                for i in range(1, remaining_slots + 1):
                     idx = int(round(i * step))
                     selected_indices.add(idx)
        all_chunks = [all_chunks[idx] for idx in sorted(list(selected_indices))]

    # ── Étape 3 : Résumé BART de chaque chunk ──
    points = []
    all_chunk_summaries = []

    for i, chunk in enumerate(all_chunks):
        chunk_summary = summarize_text(chunk["text"], min_len=40, max_len=100)
        all_chunk_summaries.append(chunk_summary)

        title = make_point_title(chunk["section_title"], chunk_summary, i + 1)

        points.append({
            "index":        i + 1,
            "title":        title,
            "summary":      chunk_summary,
            "page_ref":     chunk["page_ref"],
            "section":      chunk["section_title"],
        })

    # ── Étape 4 : Résumé global hiérarchique ──
    global_summary = generate_global_summary(all_chunk_summaries)

    # ── Étape 5 : Mots-clés sur le texte ENTIER ──
    keywords = extract_keywords(text, top_n=12)

    # Sections détectées (pour affichage)
    section_titles = list(dict.fromkeys(
        p["section"] for p in points if p["section"] != "Introduction"
    ))

    return {
        "points":         points,
        "short":          global_summary,
        "keywords":       keywords,
        "total_points":   len(points),
        "sections_found": section_titles,
        "total_pages":    max((p["page"] for p in pages), default=1) if pages else "?",
    }
