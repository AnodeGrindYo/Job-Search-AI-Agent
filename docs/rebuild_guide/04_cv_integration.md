# 04 — Intégration CV avec markitdown

## Le problème

L'implémentation originale charge le profil utilisateur depuis un export JSON custom provenant d'une application personnelle. Ce format est spécifique et non réutilisable.

**La solution universelle** : utiliser un CV standard (PDF, DOCX, PPTX, etc.) converti en Markdown via la librairie `markitdown`, puis injecté dans les prompts LLM.

## markitdown — Qu'est-ce que c'est ?

[markitdown](https://github.com/microsoft/markitdown) est une librairie Python maintenue par Microsoft qui convertit des documents riches en Markdown exploitable par un LLM.

### Formats supportés
| Format | Extension | Notes |
|--------|-----------|-------|
| PDF | `.pdf` | OCR disponible si besoin |
| Word | `.docx` | Styles, tableaux, listes |
| PowerPoint | `.pptx` | Slides → sections |
| Excel | `.xlsx` | Tableaux |
| HTML | `.html` | Nettoyage automatique |
| Texte brut | `.txt`, `.md` | Pass-through |
| Images | `.jpg`, `.png` | OCR via plugin |

### Installation
```bash
pip install "markitdown[all]"
# ou minimal (PDF + DOCX seulement) :
pip install markitdown
```

Ajouter dans `pyproject.toml` ou `requirements.txt` :
```
markitdown>=0.1.0
```

---

## Architecture d'intégration

```
user_data/mon_cv.pdf
        │
        ▼
┌────────────────┐
│  markitdown    │  Conversion document → Markdown
│  convert()     │
└───────┬────────┘
        │ (string Markdown)
        ▼
┌────────────────┐
│ build_user_    │  Formatage pour injection dans les prompts
│ context()      │
└───────┬────────┘
        │ (contexte structuré)
        ▼
┌────────────────────────────────────────────────┐
│  Tous les prompts LLM                          │
│  - Lettres de motivation (FR/EN)               │
│  - Emails de candidature (FR/EN)               │
│  - Analyse d'entreprise (profil = contexte)    │
└────────────────────────────────────────────────┘
```

---

## Implémentation

### Module `src/app/llm/user_profile.py`

```python
"""Charge et prépare le profil utilisateur à partir d'un CV."""

from pathlib import Path
from markitdown import MarkItDown


def load_cv(path: str | Path) -> str:
    """
    Charge un CV (PDF, DOCX, etc.) et retourne son contenu en Markdown.
    
    Args:
        path: Chemin vers le fichier CV.
        
    Returns:
        Le contenu du CV converti en Markdown.
        
    Raises:
        FileNotFoundError: Si le fichier n'existe pas.
        ValueError: Si le format n'est pas supporté ou la conversion échoue.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"CV file not found: {path}")

    md = MarkItDown()
    result = md.convert(str(path))

    if not result.text_content or not result.text_content.strip():
        raise ValueError(f"markitdown returned empty content for: {path}")

    return result.text_content


def build_user_context(cv_markdown: str) -> str:
    """
    Formate le markdown du CV en contexte utilisateur pour les prompts LLM.
    
    Le markdown brut est souvent suffisant — cette fonction ajoute
    un en-tête et nettoie les artefacts de conversion si nécessaire.
    """
    # Nettoyage basique
    cleaned = cv_markdown.strip()

    # Supprimer les lignes vides excessives (3+ → 2)
    import re
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    return f"Candidate profile (extracted from CV):\n\n{cleaned}"


def load_and_build_context(cv_path: str | Path) -> str:
    """
    Raccourci : charge le CV et construit le contexte en une étape.
    """
    markdown = load_cv(cv_path)
    return build_user_context(markdown)
```

### Commande CLI

```python
# Dans src/app/cli/profile.py

def register_profile_commands(subparsers):
    """Enregistre les commandes de gestion du profil utilisateur."""

    profile_parser = subparsers.add_parser("profile", help="User profile management")
    profile_sub = profile_parser.add_subparsers(dest="profile_command")

    # fastjobcrawler profile load <path>
    load_parser = profile_sub.add_parser("load", help="Load and preview CV")
    load_parser.add_argument("path", help="Path to CV file (PDF, DOCX, etc.)")

    # fastjobcrawler profile show
    profile_sub.add_parser("show", help="Show current loaded profile")


def handle_profile(args):
    from app.llm.user_profile import load_cv, build_user_context

    if args.profile_command == "load":
        markdown = load_cv(args.path)
        context = build_user_context(markdown)
        print("=== CV extrait (Markdown) ===")
        print(markdown[:2000])  # Preview
        print(f"\n... ({len(markdown)} caractères au total)")
        print("\n=== Contexte LLM ===")
        print(context[:500])

    elif args.profile_command == "show":
        # Charger le dernier CV traité depuis la config ou le cache
        print("Profile display not yet implemented")
```

---

## Intégration avec les prompts existants

### Avant (JSON custom)

```python
# Ancien format — dépendance sur une appli externe
def build_user_context(user_data: dict) -> str:
    if user_data.get("llm_ready_markdown"):
        return user_data["llm_ready_markdown"]
    
    profile = user_data.get("profile", {})
    # Extraction manuelle des champs JSON...
```

### Après (CV via markitdown)

```python
# Nouveau format — universel, basé sur un CV standard
from app.llm.user_profile import load_and_build_context

# Au démarrage du worker ou de la commande :
user_context = load_and_build_context("user_data/mon_cv.pdf")

# Injection dans les prompts (inchangé) :
prompt = LETTER_PROMPT_FR.format(
    user_context=user_context,
    company_context=company_context,
    opening_section=opening_section,
)
```

**Le reste du système n'a pas besoin de changer** — seule la source du `user_context` change, le format (string) reste identique.

---

## Gestion du CV dans le projet

### Structure recommandée
```
user_data/              # Dans .gitignore
├── mon_cv.pdf          # CV source
├── mon_cv.md           # Cache du markdown extrait (optionnel)
└── profile_context.txt # Contexte LLM pré-construit (optionnel)
```

### .gitignore
```
user_data/
```

### Cache optionnel

Pour éviter de reconvertir le CV à chaque cycle :

```python
import hashlib

def load_cv_cached(cv_path: Path, cache_dir: Path) -> str:
    """Charge le CV avec cache basé sur le hash du fichier."""
    cv_hash = hashlib.sha256(cv_path.read_bytes()).hexdigest()[:12]
    cache_path = cache_dir / f"cv_cache_{cv_hash}.md"

    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8")

    markdown = load_cv(cv_path)
    cache_path.write_text(markdown, encoding="utf-8")
    return markdown
```

---

## Test

```python
import unittest
from unittest.mock import patch, MagicMock
from app.llm.user_profile import load_cv, build_user_context


class TestUserProfile(unittest.TestCase):

    def test_build_user_context_formats_correctly(self):
        md = "# John Doe\n\nSenior Python Developer\n\n## Experience\n- 5 years Python"
        ctx = build_user_context(md)
        self.assertIn("Candidate profile", ctx)
        self.assertIn("John Doe", ctx)
        self.assertIn("Python", ctx)

    def test_build_user_context_cleans_extra_newlines(self):
        md = "Line 1\n\n\n\n\nLine 2"
        ctx = build_user_context(md)
        self.assertNotIn("\n\n\n", ctx)

    @patch("app.llm.user_profile.MarkItDown")
    def test_load_cv_calls_markitdown(self, mock_md_cls):
        mock_result = MagicMock()
        mock_result.text_content = "# Mon CV\n\nContenu extrait"
        mock_md_cls.return_value.convert.return_value = mock_result

        with patch("pathlib.Path.exists", return_value=True):
            result = load_cv("fake.pdf")
            self.assertEqual(result, "# Mon CV\n\nContenu extrait")

    @patch("app.llm.user_profile.MarkItDown")
    def test_load_cv_raises_on_empty(self, mock_md_cls):
        mock_result = MagicMock()
        mock_result.text_content = ""
        mock_md_cls.return_value.convert.return_value = mock_result

        with patch("pathlib.Path.exists", return_value=True):
            with self.assertRaises(ValueError):
                load_cv("fake.pdf")

    def test_load_cv_raises_on_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_cv("nonexistent_file.pdf")
```

---

## FAQ

### Que se passe-t-il si le CV est mal converti ?

Markitdown fait un bon travail sur les PDF bien structurés. Pour les cas problématiques :
1. Convertir le CV en DOCX d'abord (meilleure extraction)
2. Ou fournir directement un `.md` / `.txt` rédigé manuellement
3. Vérifier avec `fastjobcrawler profile load mon_cv.pdf` avant de lancer l'autopilot

### Peut-on utiliser un CV LinkedIn exporté ?

Oui — LinkedIn exporte en PDF. Markitdown le convertira. La qualité dépend de la mise en page du PDF LinkedIn.

### Faut-il un CV différent par langue ?

Non obligatoirement. Le LLM reçoit le profil et rédige dans la langue demandée par le prompt (FR ou EN). Un CV en français fonctionne pour des lettres en anglais et vice versa.

### Quelle taille de CV est supportée ?

Markitdown n'a pas de limite. Cependant, la fenêtre de contexte du LLM est limitée. Pour un modèle 8B :
- **Recommandé** : CV de 1-4 pages (< 3000 tokens après conversion)
- **Maximum pratique** : ~6000 tokens de contexte utilisateur
- Si le CV est trop long, tronquer les sections les moins pertinentes ou résumer manuellement

### Markitdown vs alternatives ?

| Librairie | Avantage | Inconvénient |
|-----------|----------|--------------|
| **markitdown** | Multi-format, maintenu par Microsoft, Markdown natif | Relativement récent |
| PyPDF2 / pdfplumber | Léger, PDF uniquement | Texte brut, pas de structure |
| python-docx | DOCX uniquement, bon contrôle | Un seul format |
| Unstructured | Très puissant, chunking natif | Lourd, complexe |
| Tika | Multi-format, mature | Nécessite Java |

**Recommandation** : markitdown est le meilleur choix pour ce cas d'usage — léger, multi-format, sortie Markdown directement exploitable par un LLM.
