"""
Thème visuel et libellés pour l'interface Cutterlab.
Aucune logique géométrique — UX et wording uniquement.
"""

from __future__ import annotations

from dataclasses import dataclass

# ── Étapes du parcours ───────────────────────────────────────────────────────

STEP_TITLES = (
    "Choisir un outil",
    "Importer un dessin",
    "Ajuster le dessin",
    "Personnaliser l'outil",
    "Votre création",
)

# ── Libellés personnalisation (affichés) ─────────────────────────────────────

LABEL_SIZE = "Taille"
LABEL_CUT_DEPTH = "Hauteur de découpe"
LABEL_RESISTANCE = "Résistance"
LABEL_STAMP_RELIEF = "Relief"
LABEL_STAMP_TYPE = "Empreinte"
LABEL_FINE_DETAILS = "Petits détails"
LABEL_ADJUST_DRAWING = "Ajuster le dessin"
LABEL_ADJUST_DRAWING_PROMPT = (
    "Le résultat n'est pas parfait ? Ajuster le dessin"
)
LABEL_ADVANCED = "Détails techniques"
LABEL_VIEW_STRUCTURE = "Voir la structure"
LABEL_HIDE_STRUCTURE = "Masquer la structure"

# ── Infobulles (paramètres visibles) ─────────────────────────────────────────

HELP_SIZE = (
    "Largeur utile de l'outil en millimètres "
    "(zone de découpe ou d'empreinte, hors poignée)."
)
HELP_CUT_DEPTH = "Profondeur de la partie qui s'enfonce dans la pâte."
HELP_RESISTANCE = (
    "Légère : paroi fine et souple. Standard : usage courant. "
    "Renforcée : paroi plus épaisse et renforts internes plus marqués."
)
HELP_STAMP_RELIEF = "Hauteur du motif en relief imprimé dans la terre."
HELP_STAMP_HANDLE = "Largeur de la poignée que vous tenez pour presser le tampon."
HELP_FINE_DETAILS = (
    "Active une meilleure fidélité pour les petits éléments et les courbes serrées. "
    "Laissez désactivé pour un résultat plus simple et plus rapide."
)
HELP_STAMP_TYPE = (
    "Motif plein : tout le dessin en relief. "
    "Contour seul : uniquement le tracé extérieur."
)
HELP_CONTOUR_SMOOTH = (
    "Une fois le contour détecté : adoucit le tracé et enlève "
    "les petites irrégularités."
)
HELP_IMPORT_FILE = (
    "Formats acceptés : SVG, PNG ou JPG. "
    "Pour une photo : feuille blanche, dessin centré, trait foncé, lumière uniforme."
)
IMPORT_PHOTO_HINT_TITLE = "Pour une photo de dessin :"
IMPORT_PHOTO_HINT_ITEMS = (
    "Feuille blanche, posée bien à plat",
    "Dessin centré, avec de la marge blanche autour",
    "Trait foncé et net (crayon, feutre ou encre)",
    "Photo de face, lumière uniforme, sans ombre sur le dessin",
)
IMPORT_FILE_FORMATS = "Formats acceptés : SVG, PNG ou JPG."

RESISTANCE_OPTIONS = ("Légère", "Standard", "Renforcée")
CUT_DEPTH_OPTIONS = ("Faible", "Standard", "Profonde")

RESISTANCE_TO_SOLIDITY = {
    "Légère": "Fine",
    "Standard": "Standard",
    "Renforcée": "Renforcée",
}
CUT_DEPTH_TO_DEPTH = {
    "Faible": "Faible",
    "Standard": "Standard",
    "Profonde": "Profonde",
}


@dataclass(frozen=True)
class ContourStyle:
    contour_cleanup: int
    denoise: int


CONTOUR_STYLE_SIMPLE = ContourStyle(contour_cleanup=4, denoise=1)
CONTOUR_STYLE_DETAILED = ContourStyle(contour_cleanup=0, denoise=0)
CONTOUR_STYLE_DEFAULT = ContourStyle(contour_cleanup=0, denoise=0)


def delivery_estimate_label(print_minutes: int) -> str:
    print_days = max(1, int(print_minutes / (60 * 5)))
    low = 3 + print_days
    high = low + 2
    return f"{low}–{high} jours ouvrés"


def format_price(price_eur: float) -> str:
    return f"{price_eur:.0f} €"


def theme_css() -> str:
    """Design system unique — fond, surfaces, texte, boutons."""
    return """
:root {
  --cl-bg: #F7F3EE;
  --cl-surface: #FFFFFF;
  --cl-surface-alt: #F3F0EC;
  --cl-text: #1F1B18;
  --cl-muted: #5F5650;
  --cl-accent: #B85A3E;
  --cl-accent-hover: #9A4A32;
  --cl-on-accent: #FFFFFF;
  --cl-border: rgba(31, 27, 24, 0.16);
  --cl-border-strong: rgba(31, 27, 24, 0.24);
  --cl-radius: 12px;
  --cl-shadow: 0 1px 3px rgba(31, 27, 24, 0.08);
  --cl-btn-h: 2.75rem;
  --cl-header-height: 5.15rem;
}

/* ── Fond & typographie globale ─────────────────────────────────────────── */
.stApp {
  background: var(--cl-bg) !important;
  color: var(--cl-text) !important;
}
header[data-testid="stHeader"] {
  display: none !important;
}
.block-container {
  padding-top: var(--cl-header-height) !important;
  max-width: min(96vw, 1440px) !important;
  padding-left: 2rem !important;
  padding-right: 2rem !important;
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"] {
  gap: 0.65rem !important;
}
[data-testid="stHorizontalBlock"] {
  gap: 0.65rem !important;
}
.stApp p, .stApp li, .stApp span, .stApp label,
.stMarkdown p, .stMarkdown span {
  color: inherit;
}
h1, h2, h3, h4, h5, h6 {
  color: var(--cl-text) !important;
  font-weight: 700 !important;
}
h1 {
  letter-spacing: -0.025em !important;
  font-size: 2rem !important;
}
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
.stSelectbox label, .stNumberInput label,
.stTextInput label, .stCheckbox label {
  color: var(--cl-text) !important;
  font-weight: 600 !important;
}
[data-testid="stCaptionContainer"],
.stCaption, [data-testid="stMarkdownContainer"] small {
  color: var(--cl-muted) !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary p {
  color: var(--cl-text) !important;
  font-weight: 600 !important;
}
.cutterlab-header-bar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 60;
  background: var(--cl-bg);
  border: none;
  box-shadow: none;
}
.cutterlab-header-bar .cutterlab-header {
  max-width: min(96vw, 1440px);
  margin: 0 auto;
  padding: 1.25rem 2rem 1rem 2rem;
  box-sizing: border-box;
}
.cutterlab-header-brand {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  min-width: 0;
}
.cutterlab-header-logo {
  flex: 0 0 auto;
  font-size: 1.65rem;
  line-height: 1;
}
.cutterlab-header-copy {
  min-width: 0;
}
.cutterlab-header h1 {
  font-size: 1.5rem !important;
  margin: 0 !important;
  padding: 0 !important;
  letter-spacing: -0.02em !important;
  line-height: 1.1 !important;
}
.cutterlab-header-tagline {
  font-size: 0.95rem;
  font-weight: 400;
  color: var(--cl-muted);
  margin: 0;
  line-height: 1.2;
}
.cutterlab-panel-title {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--cl-muted);
  margin: 0 0 0.65rem 0;
}
.cutterlab-panel-divider {
  height: 0;
  border: none;
  border-top: 1px solid var(--cl-border);
  margin: 1.15rem 0;
}
.cutterlab-panel {
  padding: 0.15rem 0;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-hero-slot) {
  background: var(--cl-surface);
  border: 1px solid var(--cl-border) !important;
  border-radius: calc(var(--cl-radius) + 6px) !important;
  box-shadow: var(--cl-shadow);
  padding: 1rem 1.25rem 0.5rem 1.25rem;
  margin: 0.75rem 0 1rem 0;
  min-height: 420px;
}
.cutterlab-hero-empty,
.cutterlab-hero-loading {
  color: var(--cl-muted);
  font-size: 1rem;
  text-align: center;
  padding: 4rem 1rem;
}
.cutterlab-hero-price {
  display: flex;
  align-items: baseline;
  gap: 1rem;
  margin: 0 0 1rem 0;
}
.cutterlab-hero-price .price-value {
  font-size: 2rem;
  font-weight: 700;
  color: var(--cl-text);
}
.cutterlab-hero-price .price-meta {
  font-size: 0.9rem;
  color: var(--cl-muted);
}
/* ── Sélection d'outil ───────────────────────────────────────────────────── */
.cutterlab-tool-chips [data-testid="stHorizontalBlock"] {
  align-items: stretch !important;
  gap: 0.65rem !important;
}
.cutterlab-tool-chips [data-testid="column"] {
  min-width: 0 !important;
}
.cutterlab-tool-chips [data-testid="stButton"] {
  width: 100% !important;
}
/* Style de base commun à tous les boutons-outils */
.cutterlab-tool-chips [data-testid="stButton"] button {
  width: 100% !important;
  min-height: 5.75rem !important;
  height: auto !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 0.3rem !important;
  padding: 0.7rem 0.4rem 0.65rem !important;
  white-space: pre-line !important;
  line-height: 1.2 !important;
  font-size: 0.78rem !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  background: var(--cl-surface) !important;
  border: 1.5px solid var(--cl-border) !important;
  border-radius: var(--cl-radius) !important;
  box-shadow: var(--cl-shadow) !important;
  opacity: 1 !important;
}
.cutterlab-tool-chips [data-testid="stButton"] button p {
  margin: 0 !important;
  line-height: inherit !important;
  font-size: inherit !important;
  font-weight: inherit !important;
  color: inherit !important;
}
.cutterlab-tool-chips [data-testid="stButton"] button p:first-child {
  font-size: 1.4rem !important;
  line-height: 1 !important;
}
/* Survol : bouton secondaire (outil disponible non sélectionné) */
.cutterlab-tool-chips [data-testid="stButton"] button[kind="secondary"]:hover,
.cutterlab-tool-chips [data-testid="stButton"] button[data-testid="baseButton-secondary"]:hover {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 1px var(--cl-accent) !important;
  background: var(--cl-surface) !important;
}
/* Outil sélectionné : bouton primary réécrit */
.cutterlab-tool-chips [data-testid="stButton"] button[kind="primary"],
.cutterlab-tool-chips [data-testid="stButton"] button[data-testid="baseButton-primary"] {
  border: 2.5px solid var(--cl-accent) !important;
  box-shadow: 0 0 0 1px var(--cl-accent) !important;
  background: var(--cl-surface) !important;
  color: var(--cl-text) !important;
  cursor: default !important;
}
/* Outil indisponible */
.cutterlab-tool-chips [data-testid="stButton"] button:disabled {
  opacity: 0.42 !important;
  cursor: not-allowed !important;
  background: var(--cl-surface-alt) !important;
  border-color: var(--cl-border) !important;
  box-shadow: none !important;
}
.cutterlab-adjust-prompt [data-testid="stButton"] button {
  background: transparent !important;
  border: 1px dashed var(--cl-border-strong) !important;
  color: var(--cl-muted) !important;
  font-weight: 600 !important;
  font-size: 0.88rem !important;
  min-height: 2.5rem !important;
  box-shadow: none !important;
}
.cutterlab-adjust-prompt [data-testid="stButton"] button:hover {
  border-color: var(--cl-accent) !important;
  color: var(--cl-accent) !important;
  background: rgba(184, 90, 62, 0.04) !important;
}
.cutterlab-tool-selected-desc {
  font-size: 0.9rem;
  color: var(--cl-muted);
  margin: 0.15rem 0 0.35rem 0;
  line-height: 1.45;
}
.cutterlab-btn-secondary [data-testid="stDownloadButton"] button {
  background: var(--cl-surface) !important;
  border: 1.5px solid var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
}
/* Resserre l'écart entre « Commander cet outil » et « Télécharger le fichier 3D ».
   On remonte directement le conteneur d'élément du bouton de téléchargement
   pour absorber les blocs markdown vides (wrappers) intercalés. */
[data-testid="stElementContainer"]:has([data-testid="stDownloadButton"]) {
  margin-top: -1.75rem !important;
}
[data-testid="stFileUploader"] {
  border: 1.5px dashed var(--cl-border-strong) !important;
  border-radius: var(--cl-radius) !important;
  background: var(--cl-surface) !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-hero-slot)
  [data-testid="stPlotlyChart"],
[data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-hero-slot)
  [data-testid="stPlotlyChart"]
  .js-plotly-plot {
  min-height: 480px !important;
}

/* ── Colonne gauche sticky (desktop) : preview visible pendant le scroll ─ */
@media (min-width: 960px) {
  [data-testid="stHorizontalBlock"]:has(.cutterlab-preview-sticky-marker) {
    align-items: flex-start !important;
  }
  [data-testid="column"]:has(.cutterlab-preview-sticky-marker) {
    position: sticky !important;
    top: max(
      calc(var(--cl-header-height) + 0.5rem),
      calc(50vh - min(400px, 44vh))
    ) !important;
    align-self: flex-start !important;
    z-index: 1 !important;
    height: fit-content !important;
    max-height: calc(100vh - 2rem) !important;
    overflow-y: auto !important;
  }
  [data-testid="column"]:not(:has(.cutterlab-preview-sticky-marker)) {
    min-height: 0 !important;
  }
  [data-testid="column"]:has(.cutterlab-preview-sticky-marker)
    [data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-hero-slot) {
    box-shadow: var(--cl-shadow), 0 10px 40px rgba(31, 27, 24, 0.10) !important;
  }
  [data-testid="column"]:has(.cutterlab-preview-sticky-marker)
    [data-testid="stPlotlyChart"],
  [data-testid="column"]:has(.cutterlab-preview-sticky-marker)
    [data-testid="stPlotlyChart"]
    .js-plotly-plot {
    max-height: min(520px, calc(100vh - 14rem)) !important;
  }
}

/* ── Séparation entre étapes ─────────────────────────────────────────────── */
.cutterlab-step-rule {
  margin: 2.25rem 0 1.35rem 0;
  height: 0;
  border: none;
  border-top: 1px solid var(--cl-border);
}

/* ── Cartes de contenu ───────────────────────────────────────────────────── */
.cutterlab-product-card,
.cutterlab-tool-card {
  background: var(--cl-surface) !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius);
  box-shadow: var(--cl-shadow);
}
.cutterlab-step-desktop h3 {
  font-size: 1.3rem !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  margin: 0 0 0.2rem 0 !important;
  padding: 0 !important;
}
.cutterlab-step-sub {
  color: var(--cl-muted) !important;
  font-size: 0.95rem;
  margin: 0 0 1.15rem 0;
  line-height: 1.45;
}

/* ── Boutons : 3 niveaux unifiés ─────────────────────────────────────────── */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] button,
[data-testid="baseButton-secondary"] {
  min-height: var(--cl-btn-h) !important;
  border-radius: var(--cl-radius) !important;
  font-weight: 600 !important;
  font-size: 0.95rem !important;
  line-height: 1.3 !important;
  border: 1.5px solid var(--cl-border-strong) !important;
  background: var(--cl-surface) !important;
  color: var(--cl-text) !important;
  box-shadow: none !important;
  transition: background 0.15s, border-color 0.15s, color 0.15s !important;
}
.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] button:hover {
  background: var(--cl-surface-alt) !important;
  border-color: var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
}
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"],
[data-testid="stFormSubmitButton"] button {
  background: var(--cl-accent) !important;
  border-color: var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover,
[data-testid="stFormSubmitButton"] button:hover {
  background: var(--cl-accent-hover) !important;
  border-color: var(--cl-accent-hover) !important;
  color: var(--cl-on-accent) !important;
}
.stButton > button:disabled,
.stDownloadButton > button:disabled {
  opacity: 0.45 !important;
  cursor: not-allowed !important;
}

/* Tertiaire = secondaire compact, même palette */
.cutterlab-btn-tertiary [data-testid="stButton"] button {
  min-height: 2.5rem !important;
  font-size: 0.9rem !important;
  font-weight: 600 !important;
  background: var(--cl-surface) !important;
  border: 1.5px solid var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
}
.cutterlab-btn-tertiary.is-active [data-testid="stButton"] button {
  border-color: var(--cl-accent) !important;
  color: var(--cl-accent) !important;
  background: var(--cl-surface) !important;
}

/* Preview 3D + toggle : rendu DOM toggle→chart, affichage chart→toggle */
.cutterlab-hero-preview-stack {
  display: flex;
  flex-direction: column-reverse;
  gap: 0.35rem;
}
/* Toggle « Voir la structure » — discret, sous la preview */
.cutterlab-structure-toggle {
  margin: 0.1rem 0 0;
  padding: 0 0.15rem;
}
.cutterlab-structure-toggle [data-testid="stToggle"] {
  width: 100%;
}
.cutterlab-structure-toggle [data-testid="stWidgetLabel"] p,
.cutterlab-structure-toggle [data-testid="stWidgetLabel"] label {
  font-size: 0.82rem !important;
  font-weight: 600 !important;
  color: var(--cl-muted) !important;
}
.cutterlab-structure-toggle [data-testid="stToggle"] label[data-baseweb="checkbox"] {
  font-size: 0.82rem;
}

/* ── Cartes outil ─────────────────────────────────────────────────────────── */
.cutterlab-tool-grid [data-testid="stHorizontalBlock"] {
  gap: 0.65rem !important;
  align-items: stretch !important;
}
.cutterlab-tool-grid [data-testid="column"] {
  min-width: 0 !important;
}
.cutterlab-tool-card,
.cutterlab-tool-grid [data-testid="stButton"] button {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.3rem;
  padding: 0.85rem 0.55rem;
  text-align: center;
  min-height: 9.5rem;
  box-sizing: border-box;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius) !important;
  background: var(--cl-surface) !important;
  box-shadow: var(--cl-shadow);
  transition: border-color 0.15s, box-shadow 0.15s;
}
.cutterlab-tool-grid [data-testid="stButton"] {
  width: 100%;
}
.cutterlab-tool-grid [data-testid="stButton"] button {
  width: 100% !important;
  min-height: 9.5rem !important;
  height: auto !important;
  white-space: pre-line !important;
  line-height: 1.35 !important;
  font-weight: 700 !important;
  font-size: 0.82rem !important;
  color: var(--cl-text) !important;
  cursor: pointer !important;
}
.cutterlab-tool-grid [data-testid="stButton"] button:hover {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 1px var(--cl-accent) !important;
  color: var(--cl-text) !important;
  background: var(--cl-surface) !important;
}
.cutterlab-tool-card.is-selected {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 1px var(--cl-accent);
}
.cutterlab-tool-card.is-soon {
  background: var(--cl-surface-alt) !important;
}
.cutterlab-tool-icon { font-size: 1.75rem; line-height: 1; }
.cutterlab-tool-title {
  font-weight: 700;
  font-size: 0.88rem;
  color: var(--cl-text);
  margin: 0;
  line-height: 1.25;
}
.cutterlab-tool-desc {
  font-size: 0.78rem;
  color: var(--cl-muted);
  margin: 0;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.cutterlab-tool-badge {
  display: inline-block;
  font-size: 0.65rem;
  font-weight: 700;
  color: var(--cl-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-top: 0.15rem;
  padding: 0.15rem 0.45rem;
  border: 1px solid var(--cl-border);
  border-radius: 999px;
  background: var(--cl-surface);
}
/* ── Import ─────────────────────────────────────────────────────────────── */
.cutterlab-import-choice [data-testid="stHorizontalBlock"] {
  gap: 0.65rem !important;
}
.cutterlab-import-zone [data-testid="stFileUploader"] {
  border: 1.5px dashed var(--cl-border-strong) !important;
  border-radius: var(--cl-radius) !important;
  background: var(--cl-surface) !important;
  padding: 0.65rem !important;
}
.cutterlab-import-zone [data-testid="stFileUploadDropzone"] {
  min-height: 150px !important;
  background: var(--cl-surface) !important;
}
.cutterlab-import-zone [data-testid="stFileUploadDropzone"] span,
.cutterlab-import-zone [data-testid="stFileUploadDropzone"] small,
.cutterlab-import-zone [data-testid="stFileUploadDropzone"] p {
  color: var(--cl-muted) !important;
}
.cutterlab-import-zone [data-testid="stFileUploader"] button {
  background: var(--cl-surface) !important;
  color: var(--cl-text) !important;
  border: 1.5px solid var(--cl-border-strong) !important;
}
.cutterlab-import-hint {
  margin: 0 0 0.65rem 0;
  padding: 0.75rem 0.85rem;
  border: 1px solid var(--cl-border);
  border-radius: var(--cl-radius);
  background: var(--cl-surface-alt);
}
.cutterlab-import-hint-title {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--cl-text);
  margin: 0 0 0.4rem 0;
}
.cutterlab-import-hint-list {
  margin: 0;
  padding-left: 1.1rem;
  font-size: 0.82rem;
  color: var(--cl-muted);
  line-height: 1.45;
}
.cutterlab-import-hint-list li + li {
  margin-top: 0.2rem;
}
.cutterlab-import-formats {
  font-size: 0.78rem;
  color: var(--cl-muted);
  margin: 0.55rem 0 0 0;
}

/* ── Produit & preview ──────────────────────────────────────────────────── */
.cutterlab-style-btns [data-testid="stHorizontalBlock"] {
  gap: 0.65rem !important;
}
.cutterlab-product-card {
  padding: 1.35rem 1.4rem;
  margin: 0.5rem 0 0.75rem 0;
}
.cutterlab-product-card h4 {
  margin: 0 0 0.85rem 0;
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--cl-text);
}
.cutterlab-product-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem 1.25rem;
}
.cutterlab-product-meta .meta-item {
  font-size: 0.88rem;
  color: var(--cl-muted);
}
.cutterlab-product-meta .meta-item strong {
  display: block;
  color: var(--cl-text);
  font-size: 1.08rem;
  font-weight: 700;
  margin-top: 0.2rem;
}
.cutterlab-preview-frame {
  border-radius: var(--cl-radius);
  overflow: hidden;
  background: var(--cl-surface);
  border: 1px solid var(--cl-border);
  padding: 0.65rem;
  margin: 0.75rem 0 0.5rem 0;
  box-shadow: var(--cl-shadow);
}
.cutterlab-preview-frame [data-testid="stPlotlyChart"] {
  min-height: 400px !important;
}
.cutterlab-crop-focus [data-testid="stCustomComponentV1"] {
  border-radius: var(--cl-radius);
  overflow: hidden;
  border: 1px solid var(--cl-border);
  box-shadow: var(--cl-shadow);
}
.cutterlab-shape-preview [data-testid="stImage"] img {
  border-radius: var(--cl-radius);
  border: 1px solid var(--cl-border);
  box-shadow: var(--cl-shadow);
  background: #f8f8f8;
}
.cutterlab-svg-preview {
  margin: 0 0 0.5rem 0;
  padding: 0.75rem;
  background: var(--cl-surface);
  border: 1px solid var(--cl-border);
  border-radius: var(--cl-radius);
  box-shadow: var(--cl-shadow);
  display: flex;
  align-items: center;
  justify-content: center;
}
.cutterlab-svg-preview img {
  max-width: 100%;
  max-height: 220px;
  object-fit: contain;
  display: block;
}
.cutterlab-advanced-panel + div {
  margin-top: 0.25rem;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-advanced-panel) {
  margin-bottom: 0.5rem;
}

/* ── Champs de formulaire ───────────────────────────────────────────────── */
.stNumberInput input, .stTextInput input,
.stSelectbox [data-baseweb="select"] {
  border-color: var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
  background: var(--cl-surface) !important;
}
.stNumberInput input:focus, .stTextInput input:focus {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 1px var(--cl-accent) !important;
}

/* ── Alertes Streamlit ──────────────────────────────────────────────────── */
[data-testid="stAlert"] {
  border-radius: var(--cl-radius) !important;
  border: 1px solid var(--cl-border) !important;
}
[data-testid="stAlert"] p, [data-testid="stAlert"] div {
  color: var(--cl-text) !important;
}

/* ── Feedback flottant ──────────────────────────────────────────────────── */
.cutterlab-feedback-fab {
  position: fixed;
  bottom: 1.15rem;
  right: 1.15rem;
  z-index: 1000;
  display: flex;
  align-items: center;
  gap: 0.6rem;
}
.cutterlab-feedback-text {
  margin: 0;
  padding: 0.4rem 0.7rem;
  font-size: 0.78rem;
  line-height: 1.3;
  color: var(--cl-muted);
  background: var(--cl-surface);
  border: 1px solid var(--cl-border);
  border-radius: 999px;
  box-shadow: var(--cl-shadow);
  white-space: nowrap;
}
.cutterlab-feedback-fab a.cutterlab-feedback-link,
.cutterlab-feedback-fab summary {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 2.65rem;
  height: 2.65rem;
  border-radius: 999px;
  background: var(--cl-surface);
  color: var(--cl-muted) !important;
  text-decoration: none;
  font-size: 1.1rem;
  line-height: 1;
  box-shadow: var(--cl-shadow);
  border: 1px solid var(--cl-border);
  cursor: pointer;
  list-style: none;
}
.cutterlab-feedback-fab a.cutterlab-feedback-link:hover,
.cutterlab-feedback-fab summary:hover {
  border-color: var(--cl-accent);
  color: var(--cl-accent) !important;
}
.cutterlab-feedback-fab summary::-webkit-details-marker { display: none; }
.cutterlab-feedback-fab details { position: relative; }
.cutterlab-feedback-menu {
  position: absolute;
  right: 0;
  bottom: calc(100% + 0.55rem);
  min-width: 11rem;
  padding: 0.35rem;
  border-radius: var(--cl-radius);
  background: var(--cl-surface);
  border: 1px solid var(--cl-border);
  box-shadow: var(--cl-shadow);
}
.cutterlab-feedback-menu a {
  display: block;
  padding: 0.55rem 0.7rem;
  border-radius: 8px;
  color: var(--cl-text) !important;
  text-decoration: none;
  font-size: 0.9rem;
  white-space: nowrap;
}
.cutterlab-feedback-menu a:hover {
  background: var(--cl-surface-alt);
}

/* ── Mobile ─────────────────────────────────────────────────────────────── */
@media (max-width: 959px) {
  [data-testid="column"]:has(.cutterlab-preview-sticky-marker) {
    position: static !important;
    top: auto !important;
    max-height: none !important;
    overflow: visible !important;
  }
  [data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-hero-slot) {
    position: static !important;
    top: auto !important;
    max-height: none !important;
  }
  .cutterlab-tool-card,
  .cutterlab-tool-grid [data-testid="stButton"] button {
    min-height: 8rem !important;
  }
  .cutterlab-product-meta { grid-template-columns: 1fr; }
  .cutterlab-preview-frame [data-testid="stPlotlyChart"] {
    min-height: 260px !important;
  }
  .cutterlab-step {
    display: block;
    background: var(--cl-surface);
    border: 1px solid var(--cl-border);
    border-radius: var(--cl-radius);
    padding: 0.65rem 0.85rem;
    margin: 0.75rem 0 0.35rem 0;
    font-weight: 600;
    font-size: 0.95rem;
    color: var(--cl-text);
  }
  .cutterlab-step-num {
    display: inline-block;
    background: var(--cl-accent);
    color: var(--cl-on-accent);
    border-radius: 999px;
    width: 1.4rem;
    height: 1.4rem;
    line-height: 1.4rem;
    text-align: center;
    font-size: 0.75rem;
    margin-right: 0.45rem;
  }
  .cutterlab-feedback-fab {
    bottom: 0.85rem;
    right: 0.85rem;
    gap: 0.45rem;
  }
  .cutterlab-feedback-text {
    font-size: 0.75rem;
    padding: 0.35rem 0.6rem;
    max-width: 9.5rem;
    white-space: normal;
    text-align: right;
  }
}
@media (min-width: 769px) {
  .cutterlab-step { display: none !important; }
  .cutterlab-mobile-only { display: none !important; }
}
.cutterlab-step-desktop h3 { margin: 0; padding: 0; }

"""
