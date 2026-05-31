"use strict";

/* ── DOM Elements ── */
const dropZone          = document.getElementById("dropZone");
const pdfInput          = document.getElementById("pdfInput");
const dropZoneInner     = document.getElementById("dropZoneInner");
const fileSelectedState = document.getElementById("fileSelectedState");
const selectedFileName  = document.getElementById("selectedFileName");
const selectedFileSize  = document.getElementById("selectedFileSize");
const changeFileBtn     = document.getElementById("changeFileBtn");
const analyzeBtn        = document.getElementById("analyzeBtn");
const errorAlert        = document.getElementById("errorAlert");
const errorText         = document.getElementById("errorText");
const uploadCard        = document.getElementById("uploadCard");
const loadingCard       = document.getElementById("loadingCard");
const resultsSection    = document.getElementById("resultsSection");
const step1             = document.getElementById("step1");
const step2             = document.getElementById("step2");
const step3             = document.getElementById("step3");
const statWords         = document.getElementById("statWords");
const statPages         = document.getElementById("statPages");
const statPoints        = document.getElementById("statPoints");
const statKeywords      = document.getElementById("statKeywords");
const pointsList        = document.getElementById("pointsList");
const sectionsList      = document.getElementById("sectionsList");
const shortSummary      = document.getElementById("shortSummary");
const keywordsCloud     = document.getElementById("keywordsCloud");
const extractedText     = document.getElementById("extractedText");
const downloadBtn       = document.getElementById("downloadBtn");
const resetBtn          = document.getElementById("resetBtn");
const themeToggle       = document.getElementById("themeToggle");
const themeIcon         = document.getElementById("themeIcon");

/* ── State ── */
let selectedFile     = null;
let currentSummaries = null;

/* ══════════════════════════════
   DARK MODE
══════════════════════════════ */
function initTheme() {
  const saved = localStorage.getItem("theme");
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  applyTheme(saved || (prefersDark ? "dark" : "light"));
}
function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  themeIcon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
  localStorage.setItem("theme", theme);
}
themeToggle.addEventListener("click", () => {
  applyTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark");
});
initTheme();

/* ══════════════════════════════
   FILE HANDLING
══════════════════════════════ */
function handleFileSelected(file) {
  if (!file) return;
  if (file.type !== "application/pdf" && !file.name.endsWith(".pdf")) {
    showError("Seuls les fichiers PDF sont acceptés."); return;
  }
  if (file.size > 32 * 1024 * 1024) {
    showError("Le fichier dépasse la limite de 32 MB."); return;
  }
  hideError();
  selectedFile = file;
  selectedFileName.textContent = file.name;
  selectedFileSize.textContent = formatFileSize(file.size);
  dropZoneInner.classList.add("d-none");
  fileSelectedState.classList.remove("d-none");
  analyzeBtn.disabled = false;
}

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

pdfInput.addEventListener("change", (e) => { if (e.target.files[0]) handleFileSelected(e.target.files[0]); });
dropZone.addEventListener("click", (e) => { if (!e.target.closest(".btn-change")) pdfInput.click(); });
dropZone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pdfInput.click(); } });
changeFileBtn.addEventListener("click", (e) => { e.stopPropagation(); resetFileSelection(); pdfInput.click(); });
dropZone.addEventListener("dragover", (e) => { e.preventDefault(); dropZone.classList.add("dragover"); });
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
dropZone.addEventListener("drop", (e) => {
  e.preventDefault(); dropZone.classList.remove("dragover");
  if (e.dataTransfer.files[0]) handleFileSelected(e.dataTransfer.files[0]);
});

function resetFileSelection() {
  selectedFile = null;
  pdfInput.value = "";
  dropZoneInner.classList.remove("d-none");
  fileSelectedState.classList.add("d-none");
  analyzeBtn.disabled = true;
  hideError();
}

/* ══════════════════════════════
   UPLOAD & ANALYZE
══════════════════════════════ */
analyzeBtn.addEventListener("click", async () => {
  if (!selectedFile) return;
  showLoading();
  animateLoadingSteps();

  const formData = new FormData();
  formData.append("pdf", selectedFile);

  try {
    const response = await fetch("/upload", { method: "POST", body: formData });
    const data = await response.json();
    if (!response.ok || data.error) throw new Error(data.error || "Erreur serveur.");
    displayResults(data);
  } catch (err) {
    showUpload();
    showError(err.message || "Une erreur inattendue est survenue.");
  }
});

/* ══════════════════════════════
   LOADING ANIMATION
══════════════════════════════ */
function animateLoadingSteps() {
  [step1, step2, step3].forEach(s => {
    s.classList.remove("active", "done");
    s.querySelector(".step-dot").classList.remove("active");
  });
  step1.classList.add("active");
  step1.querySelector(".step-dot").classList.add("active");

  setTimeout(() => {
    step1.classList.remove("active"); step1.classList.add("done");
    step1.querySelector(".step-dot").classList.remove("active");
    step2.classList.add("active");
    step2.querySelector(".step-dot").classList.add("active");
  }, 3000);

  setTimeout(() => {
    step2.classList.remove("active"); step2.classList.add("done");
    step2.querySelector(".step-dot").classList.remove("active");
    step3.classList.add("active");
    step3.querySelector(".step-dot").classList.add("active");
  }, 8000);
}

/* ══════════════════════════════
   DISPLAY RESULTS
══════════════════════════════ */
function displayResults(data) {
  currentSummaries = data.summaries;
  const points         = data.summaries.points        || [];
  const keywords       = data.summaries.keywords      || [];
  const sectionsFound  = data.summaries.sections_found || [];
  const globalSummary  = data.summaries.short          || "";

  /* ── Stats ── */
  statWords.textContent    = (data.stats.word_count   || 0).toLocaleString("fr-FR");
  statPages.textContent    = data.stats.total_pages   || "?";
  statPoints.textContent   = points.length;
  statKeywords.textContent = keywords.length;

  /* ── Points list ── */
  pointsList.innerHTML = "";

  // Group points by section for visual hierarchy
  let currentSection = null;

  points.forEach((point) => {
    // Section header
    if (point.section && point.section !== currentSection) {
      currentSection = point.section;
      const sectionHeader = document.createElement("div");
      sectionHeader.className = "section-header";
      sectionHeader.innerHTML = `<i class="bi bi-bookmark-fill me-2"></i>${escapeHtml(point.section)}`;
      pointsList.appendChild(sectionHeader);
    }

    const card = document.createElement("div");
    card.className = "point-card";
    card.innerHTML = `
      <div class="point-header">
        <div class="point-number">${point.index}</div>
        <div class="point-title">${escapeHtml(point.title)}</div>
        <button class="copy-btn" title="Copier ce point">
          <i class="bi bi-clipboard"></i>
        </button>
      </div>
      <div class="point-body">
        <p class="point-summary">${escapeHtml(point.summary)}</p>
        <div class="point-ref">
          <i class="bi bi-bookmark-fill me-1"></i>Source : ${escapeHtml(point.page_ref)}
        </div>
      </div>
    `;

    // Copy button
    card.querySelector(".copy-btn").addEventListener("click", async (e) => {
      const btn = e.currentTarget;
      try {
        await navigator.clipboard.writeText(point.summary);
        btn.classList.add("copied");
        btn.innerHTML = '<i class="bi bi-check2"></i>';
        setTimeout(() => { btn.classList.remove("copied"); btn.innerHTML = '<i class="bi bi-clipboard"></i>'; }, 1800);
      } catch {}
    });

    pointsList.appendChild(card);
  });

  /* ── Global Summary (Résumé Global tab) ── */
  shortSummary.textContent = globalSummary || "—";

  /* ── Keywords ── */
  keywordsCloud.innerHTML = "";
  keywords.forEach((kw, i) => {
    const span = document.createElement("span");
    span.className = "keyword-tag";
    // Make earlier (more frequent) keywords slightly larger
    const sizes = ["1rem", "0.95rem", "0.9rem", "0.88rem", "0.85rem"];
    span.style.fontSize = sizes[Math.min(i, sizes.length - 1)];
    span.innerHTML = `<i class="bi bi-hash"></i>${kw}`;
    keywordsCloud.appendChild(span);
  });

  /* ── Sections ── */
  if (sectionsList) {
    sectionsList.innerHTML = "";
    if (sectionsFound.length === 0) {
      sectionsList.innerHTML = '<p class="text-muted">Aucune structure de chapitre/section détectée automatiquement.</p>';
    } else {
      sectionsFound.forEach((sec, i) => {
        const item = document.createElement("div");
        item.className = "section-list-item";
        item.innerHTML = `
          <span class="section-num">${i + 1}</span>
          <span class="section-name">${escapeHtml(sec)}</span>
        `;
        sectionsList.appendChild(item);
      });
    }
  }

  /* ── Text Preview ── */
  extractedText.textContent = data.extracted_text || "—";

  showResults();
}

/* ══════════════════════════════
   TABS
══════════════════════════════ */
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    document.querySelectorAll(".tab-pane").forEach(p => p.classList.add("d-none"));
    document.getElementById(`tab-${btn.dataset.tab}`).classList.remove("d-none");
  });
});

/* ══════════════════════════════
   DOWNLOAD PDF
══════════════════════════════ */
downloadBtn.addEventListener("click", async () => {
  if (!currentSummaries) return;

  const originalHTML = downloadBtn.innerHTML;
  downloadBtn.innerHTML = '<i class="bi bi-hourglass-split me-1"></i>Génération…';
  downloadBtn.disabled = true;

  try {
    const response = await fetch("/download-pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        summaries: currentSummaries,
        filename: selectedFile ? selectedFile.name.replace(".pdf", "") : "resume",
      }),
    });

    if (!response.ok) throw new Error("Erreur génération PDF");

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${selectedFile ? selectedFile.name.replace(".pdf", "") : "resume"}_resume.pdf`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);

  } catch (err) {
    alert("Erreur lors de la génération du PDF : " + err.message);
  } finally {
    downloadBtn.innerHTML = originalHTML;
    downloadBtn.disabled = false;
  }
});

/* ══════════════════════════════
   RESET
══════════════════════════════ */
resetBtn.addEventListener("click", () => {
  currentSummaries = null;
  resetFileSelection();
  showUpload();
  document.querySelectorAll(".tab-btn").forEach((b, i) => b.classList.toggle("active", i === 0));
  document.querySelectorAll(".tab-pane").forEach((p, i) => p.classList.toggle("d-none", i !== 0));
});

/* ══════════════════════════════
   HELPERS
══════════════════════════════ */
function showLoading() {
  uploadCard.classList.add("d-none");
  loadingCard.classList.remove("d-none");
  resultsSection.classList.add("d-none");
}
function showUpload() {
  uploadCard.classList.remove("d-none");
  loadingCard.classList.add("d-none");
  resultsSection.classList.add("d-none");
}
function showResults() {
  step3.classList.remove("active"); step3.classList.add("done");
  setTimeout(() => {
    uploadCard.classList.add("d-none");
    loadingCard.classList.add("d-none");
    resultsSection.classList.remove("d-none");
  }, 500);
}
function showError(msg) { errorText.textContent = msg; errorAlert.classList.remove("d-none"); }
function hideError()    { errorAlert.classList.add("d-none"); }
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
