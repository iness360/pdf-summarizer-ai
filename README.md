# 📄 PDF Summarizer AI
### Générateur Automatique de Résumés de Documents PDF

> **Projet Universitaire** — Intelligence Artificielle · NLP · Flask · HuggingFace Transformers

---

## 🧠 Description

**PDF Summarizer AI** est une application web complète qui permet de :

1. **Uploader** n'importe quel document PDF
2. **Extraire** automatiquement le texte avec PyMuPDF
3. **Générer** 3 niveaux de résumés via le modèle `facebook/bart-large-cnn` (HuggingFace)
4. **Afficher** les points clés, mots-clés et statistiques
5. **Télécharger** le résumé au format `.txt`

---

## 🏗️ Architecture du Projet

```
pdf-summarizer/
│
├── app.py                  ← Serveur Flask (routes + logique principale)
├── requirements.txt        ← Dépendances Python
├── README.md               ← Ce fichier
├── .gitignore              ← Fichiers ignorés par Git
│
├── static/
│   ├── style.css           ← Design (variables CSS, dark mode, responsive)
│   └── script.js           ← Logique frontend (upload, AJAX, affichage)
│
├── templates/
│   └── index.html          ← Interface HTML Bootstrap 5
│
├── uploads/                ← Dossier temporaire (auto-nettoyé)
│
└── utils/
    ├── __init__.py
    ├── pdf_extractor.py    ← Extraction texte avec PyMuPDF
    └── summarizer.py       ← IA BART-Large-CNN (HuggingFace)
```

---

## 🔬 Stack Technique

| Couche | Technologie | Rôle |
|--------|-------------|------|
| Frontend | HTML5 + CSS3 + JS | Interface utilisateur |
| Styling | Bootstrap 5 + CSS Variables | Design responsive / dark mode |
| Backend | Python Flask | API REST + routage |
| Extraction PDF | PyMuPDF (fitz) | Lecture et nettoyage du texte |
| IA / NLP | HuggingFace Transformers | Pipeline de summarization |
| Modèle | `facebook/bart-large-cnn` | Génération des résumés |

---

## ⚙️ Installation

### Prérequis

- Python **3.10+**
- pip
- (Optionnel) GPU CUDA pour des performances améliorées

### Étapes

```bash
# 1. Cloner le dépôt
git clone https://github.com/VOTRE_USERNAME/pdf-summarizer.git
cd pdf-summarizer

# 2. Créer un environnement virtuel (recommandé)
python -m venv venv

# Activer l'environnement
# Windows :
venv\Scripts\activate
# macOS / Linux :
source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Créer le dossier uploads (si absent)
mkdir uploads
```

> ⚠️ **Note** : Le modèle `facebook/bart-large-cnn` (~1.6 GB) sera téléchargé automatiquement lors du premier lancement. Assurez-vous d'avoir une connexion internet.

---

## 🚀 Lancement

```bash
# Démarrer le serveur Flask
python app.py
```

Puis ouvrez votre navigateur sur :

```
http://localhost:5000
```

---

## 🖥️ Fonctionnalités

| Fonctionnalité | Description |
|----------------|-------------|
| 📤 Upload PDF | Formulaire + drag-and-drop |
| 📝 Résumé Court | ~80 tokens — 1 paragraphe |
| 📄 Résumé Moyen | ~150 tokens — 2-3 paragraphes |
| 📚 Résumé Détaillé | ~200 tokens/chunk — document complet |
| 🔑 Points Clés | Phrases essentielles extraites |
| 🏷️ Mots-clés | Top 10 termes fréquents |
| 📊 Statistiques | Nombre de mots et caractères |
| 📋 Copier | Bouton copier pour chaque résumé |
| ⬇️ Télécharger | Export `.txt` du résumé complet |
| 🌙 Dark Mode | Thème sombre/clair avec mémoire |
| 📱 Responsive | Compatible mobile et tablette |

---

## 🤖 Modèle IA

**`facebook/bart-large-cnn`** est un modèle de type Seq2Seq (Transformer) entraîné sur :
- **CNN / DailyMail** : milliers d'articles de presse résumés
- Tâche : **Abstractive Summarization** (génération de texte nouveau, pas extraction)

**Paramètres utilisés :**

```python
pipeline("summarization", model="facebook/bart-large-cnn")
# min_length / max_length : ajustés par type de résumé
# no_repeat_ngram_size=3  : évite les répétitions
# do_sample=False         : résumé déterministe
```

---

## 🌐 Déploiement GitHub

```bash
# 1. Initialiser Git (si pas encore fait)
git init

# 2. Ajouter tous les fichiers
git add .

# 3. Premier commit
git commit -m "🎉 Initial commit — PDF Summarizer AI"

# 4. Lier au dépôt GitHub (remplacez l'URL)
git remote add origin https://github.com/VOTRE_USERNAME/pdf-summarizer.git

# 5. Pousser le code
git push -u origin main
```

### Créer le dépôt sur GitHub

1. Allez sur [github.com](https://github.com) → **New repository**
2. Nom : `pdf-summarizer`
3. Visibilité : Public ou Private
4. **Ne pas** initialiser avec README (vous l'avez déjà)
5. Cliquez **Create repository**

---

## 📈 Améliorations Futures

- [ ] **Export PDF** du résumé avec ReportLab
- [ ] **Text-to-Speech** avec l'API Web Speech
- [ ] **Multilingue** : support FR/EN/AR avec modèles dédiés
- [ ] **Historique** : sauvegarde des résumés en base de données (SQLite)
- [ ] **API REST** documentée avec Swagger/OpenAPI
- [ ] **Déploiement cloud** : Render, Railway ou Hugging Face Spaces
- [ ] **Chunking avancé** : découpage sémantique (LangChain)
- [ ] **Résumé interactif** : questions-réponses sur le PDF (RAG)
- [ ] **Authentification** utilisateur

---

## 👤 Auteur

Projet universitaire réalisé dans le cadre du cours **Intelligence Artificielle & NLP**.

---

## 📄 Licence

MIT License — Libre d'utilisation et de modification.
