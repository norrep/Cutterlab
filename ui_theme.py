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
  --cl-bg: #FFFFFF;
  --cl-bg-soft: #F5F5F5;
  --cl-surface: #FFFFFF;
  --cl-surface-alt: #F5F5F5;
  --cl-text: #111111;
  --cl-muted: #666666;
  --cl-accent: #111111;
  --cl-accent-soft: rgba(17, 17, 17, 0.06);
  --cl-accent-hover: #333333;
  --cl-on-accent: #FFFFFF;
  --cl-border: #E8E8E8;
  --cl-border-strong: #D0D0D0;
  --cl-radius: 8px;
  --cl-radius-sm: 6px;
  --cl-shadow: none;
  --cl-shadow-md: 0 4px 24px rgba(0, 0, 0, 0.07);
  --cl-btn-h: 2.75rem;
  --cl-input-h: 2.75rem;
  --cl-nav-h: 2.5rem;
  --cl-page-max: 1140px;
  --cl-page-gutter: 1.25rem;
  --cl-header-height: 3.75rem;
  --cl-footer-h: 2.75rem;
  --cl-font: "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
}

/* ── Fond & typographie globale ─────────────────────────────────────────── */
.stApp {
  background: var(--cl-bg) !important;
  color: var(--cl-text) !important;
  font-family: var(--cl-font) !important;
}
header[data-testid="stHeader"] {
  display: none !important;
}
.block-container {
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"] {
  gap: 0.5rem !important;
}
[data-testid="stHorizontalBlock"] {
  gap: 0.5rem !important;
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
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stHorizontalBlock"] {
  align-items: stretch !important;
  gap: 0.45rem !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stColumn"] {
  min-width: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] {
  width: 100% !important;
}
/* Style de base commun à tous les boutons-outils */
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button {
  width: 100% !important;
  min-height: 3.25rem !important;
  height: auto !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  gap: 0.15rem !important;
  padding: 0.45rem 0.35rem 0.4rem !important;
  white-space: pre-line !important;
  line-height: 1.15 !important;
  font-size: 0.72rem !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  background: var(--cl-surface) !important;
  border: 1.5px solid var(--cl-border) !important;
  border-radius: var(--cl-radius-sm) !important;
  box-shadow: var(--cl-shadow) !important;
  opacity: 1 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button p {
  margin: 0 !important;
  line-height: inherit !important;
  font-size: inherit !important;
  font-weight: inherit !important;
  color: inherit !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button p:first-child {
  font-size: 1.05rem !important;
  line-height: 1 !important;
}
/* Survol : bouton secondaire (outil disponible non sélectionné) */
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button[kind="secondary"]:hover,
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button[data-testid="baseButton-secondary"]:hover {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 1px var(--cl-accent) !important;
  background: var(--cl-surface) !important;
}
/* Outil sélectionné : bouton primary réécrit */
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button[kind="primary"],
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button[data-testid="baseButton-primary"] {
  border: 2.5px solid var(--cl-accent) !important;
  box-shadow: 0 0 0 1px var(--cl-accent) !important;
  background: var(--cl-surface) !important;
  color: var(--cl-text) !important;
  cursor: default !important;
}
/* Outil indisponible */
[data-testid="stVerticalBlock"]:has(.cutterlab-tool-chips) [data-testid="stButton"] button:disabled {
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
  font-weight: 500 !important;
  font-size: 0.8125rem !important;
  min-height: 2.25rem !important;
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
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stDownloadButton"] > button {
  background: var(--cl-surface) !important;
  border: 1.5px solid var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
}
/* Resserre l'écart entre « Commander » et « Télécharger » dans le dock bas uniquement. */
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stElementContainer"]:has([data-testid="stDownloadButton"]) {
  margin-top: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-btn-primary {
  margin: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  .stButton > button[kind="primary"],
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  .stButton > button[data-testid="baseButton-primary"] {
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  visibility: visible !important;
  opacity: 1 !important;
  width: 100% !important;
  min-height: var(--cl-btn-h) !important;
  background: var(--cl-accent) !important;
  border-color: var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  .stButton > button[kind="primary"]:hover,
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  .stButton > button[data-testid="baseButton-primary"]:hover {
  background: var(--cl-accent-hover) !important;
  border-color: var(--cl-accent-hover) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stColumn"]:has(.cutterlab-panel-action-btn) {
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-end !important;
  align-items: stretch !important;
  flex: 0 0 11.25rem !important;
  width: 11.25rem !important;
  max-width: 11.25rem !important;
  min-width: 11.25rem !important;
  margin-left: auto !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stHorizontalBlock"] {
  align-items: flex-end !important;
  gap: 1rem !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cutterlab-panel-price) {
  flex: 1 1 auto !important;
  min-width: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stColumn"]:has(.cutterlab-panel-action-btn) .stButton,
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-row-actions)
  [data-testid="stColumn"]:has(.cutterlab-panel-action-btn) [data-testid="stDownloadButton"] {
  width: 100% !important;
  max-width: 11.25rem !important;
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
  [data-testid="stColumn"]:has(.cutterlab-preview-sticky-marker) {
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
  [data-testid="stColumn"]:not(:has(.cutterlab-preview-sticky-marker)) {
    min-height: 0 !important;
  }
  [data-testid="stColumn"]:has(.cutterlab-preview-sticky-marker)
    [data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-hero-slot) {
    box-shadow: var(--cl-shadow), 0 10px 40px rgba(31, 27, 24, 0.10) !important;
  }
  [data-testid="stColumn"]:has(.cutterlab-preview-sticky-marker)
    [data-testid="stPlotlyChart"],
  [data-testid="stColumn"]:has(.cutterlab-preview-sticky-marker)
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

/* Marqueurs HTML — spans invisibles (évite les divs ouverts autour des widgets) */
[data-testid="stElementContainer"]:has(.cutterlab-crop-focus),
[data-testid="stElementContainer"]:has(.cutterlab-tool-chips),
[data-testid="stElementContainer"]:has(.cutterlab-import-zone),
[data-testid="stElementContainer"]:has(.cutterlab-structure-toggle) {
  display: none !important;
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-structure-toggle) {
  margin: 0.1rem 0 0 !important;
  padding: 0 0.15rem !important;
}

/* Preview 3D + toggle : rendu DOM toggle→chart, affichage chart→toggle */
[data-testid="stVerticalBlock"]:has(.cutterlab-structure-toggle) [data-testid="stToggle"] {
  width: 100%;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-structure-toggle) [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(.cutterlab-structure-toggle) [data-testid="stWidgetLabel"] label {
  font-size: 0.75rem !important;
  font-weight: 500 !important;
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-structure-toggle) [data-testid="stToggle"] label[data-baseweb="checkbox"] {
  font-size: 0.82rem;
}

/* ── Cartes outil ─────────────────────────────────────────────────────────── */
.cutterlab-tool-grid [data-testid="stHorizontalBlock"] {
  gap: 0.65rem !important;
  align-items: stretch !important;
}
.cutterlab-tool-grid [data-testid="stColumn"] {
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
[data-testid="stVerticalBlock"]:has(.cutterlab-import-zone) [data-testid="stFileUploader"] {
  border: 1.5px dashed var(--cl-border-strong) !important;
  border-radius: var(--cl-radius) !important;
  background: var(--cl-surface) !important;
  padding: 0.65rem !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-import-zone) [data-testid="stFileUploadDropzone"] {
  min-height: 150px !important;
  background: var(--cl-surface) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-import-zone) [data-testid="stFileUploadDropzone"] span,
[data-testid="stVerticalBlock"]:has(.cutterlab-import-zone) [data-testid="stFileUploadDropzone"] small,
[data-testid="stVerticalBlock"]:has(.cutterlab-import-zone) [data-testid="stFileUploadDropzone"] p {
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-import-zone) [data-testid="stFileUploader"] button {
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
  font-size: 0.6875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--cl-muted);
  margin: 0 0 0.35rem 0;
}
.cutterlab-import-hint-list {
  margin: 0;
  padding-left: 1.1rem;
  font-size: 0.8125rem;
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
[data-testid="stColumn"]:has(.cutterlab-crop-focus) [data-testid="stCustomComponentV1"] {
  border-radius: var(--cl-radius);
  overflow: hidden;
  border: 1px solid var(--cl-border);
  box-shadow: var(--cl-shadow);
  width: 100% !important;
  max-width: 100% !important;
}
[data-testid="stColumn"]:has(.cutterlab-crop-focus) [data-testid="stCustomComponentV1"] iframe {
  width: 100% !important;
  max-width: 100% !important;
  display: block;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stColumn"]:has(.cutterlab-crop-focus) [data-testid="stCustomComponentV1"] {
  max-width: 100% !important;
  margin: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(.cl-correction-pane--photo) {
  align-items: stretch !important;
  gap: 0.75rem !important;
  width: 100% !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stHorizontalBlock"]:has(.cl-correction-pane--photo)
  > [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo),
[data-testid="stColumn"]:has(.cl-correction-pane--shape) {
  background: var(--cl-surface) !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius) !important;
  padding: 0.75rem 0.85rem 0.95rem !important;
  box-sizing: border-box !important;
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04), 0 2px 8px rgba(17, 17, 17, 0.05) !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stCaptionContainer"],
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stCaptionContainer"] {
  margin: 0 0 0.4rem 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stCaptionContainer"] p,
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stCaptionContainer"] p {
  font-size: 0.8125rem !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  text-transform: none !important;
  line-height: 1.3 !important;
  margin: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.cl-correction-pane--shape) > [data-testid="stVerticalBlock"] {
  gap: 0 !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-shape-preview) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stElementContainer"]:has([data-testid="stImage"]) {
  margin: 0 !important;
  padding: 0 !important;
  display: flex !important;
  justify-content: flex-start !important;
  align-items: flex-start !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stImage"] {
  display: block !important;
  max-width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
  text-align: left !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stImage"] img {
  width: auto !important;
  max-width: 100% !important;
  object-fit: contain !important;
  object-position: left top !important;
  margin: 0 !important;
  display: block !important;
  border-radius: var(--cl-radius-sm);
  border: 1px solid var(--cl-border);
  background: var(--cl-bg-soft);
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stElementContainer"]:has(.cl-correction-hint),
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stElementContainer"]:has(.cl-correction-empty),
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stMarkdownContainer"]:has(.cl-correction-hint),
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stMarkdownContainer"]:has(.cl-correction-empty) {
  margin: 0.75rem 0 0 0 !important;
  padding: 0 !important;
  width: 100% !important;
  max-width: none !important;
}
.cl-correction-hint,
.cl-correction-empty {
  font-size: 0.8125rem;
  color: var(--cl-muted);
  line-height: 1.55;
  margin: 0;
  padding: 0;
  text-align: left;
  white-space: normal;
  word-break: normal;
  overflow-wrap: anywhere;
}
.cl-correction-empty {
  text-align: left;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stVerticalBlockBorderWrapper"] {
  margin-bottom: 0.65rem;
}
[data-testid="stElementContainer"]:has(.cl-correction-pane--photo),
[data-testid="stElementContainer"]:has(.cl-correction-pane--shape) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stCaptionContainer"] {
  margin-bottom: 0.15rem;
}
.cutterlab-param-reset [data-testid="stButton"],
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin-top: 1.85rem;
  width: auto !important;
  max-width: 2.5rem !important;
  flex: 0 0 auto !important;
}
.cutterlab-param-reset--compact [data-testid="stButton"],
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin-top: 0.15rem;
}
.cutterlab-param-reset [data-testid="stButton"] button,
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] button {
  min-height: 2rem !important;
  height: 2rem !important;
  width: 2.25rem !important;
  min-width: 2.25rem !important;
  max-width: 2.25rem !important;
  padding: 0 !important;
  font-size: 0.95rem !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) {
  align-items: flex-end !important;
  gap: 0.35rem !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) > [data-testid="stColumn"]:first-child {
  flex: 1 1 0 !important;
  min-width: 0 !important;
  width: auto !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) > [data-testid="stColumn"]:last-child {
  flex: 0 0 2.25rem !important;
  width: 2.25rem !important;
  min-width: 2.25rem !important;
  max-width: 2.25rem !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stSlider"],
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stSlider"] > div {
  width: 100% !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-param-row),
[data-testid="stElementContainer"]:has(.cutterlab-param-reset) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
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

/* Feedback flottant — désactivé (déplacé dans le footer) */
.cutterlab-feedback-fab {
  display: none !important;
}

/* ── Mobile ─────────────────────────────────────────────────────────────── */
@media (max-width: 959px) {
  [data-testid="stColumn"]:has(.cutterlab-preview-sticky-marker) {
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
}
@media (min-width: 769px) {
  .cutterlab-step { display: none !important; }
  .cutterlab-mobile-only { display: none !important; }
}
.cutterlab-step-desktop h3 { margin: 0; padding: 0; }

"""


def modern_shell_css() -> str:
    """Design system — inspiré StickerApp : blanc, grille produits, épuré."""
    return """
/* ── Layout global ─────────────────────────────────────────────────────── */
.stApp {
  overflow-x: clip !important;
}
.block-container {
  max-width: var(--cl-page-max) !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding-top: 0 !important;
  padding-bottom: calc(2.5rem + var(--cl-footer-h)) !important;
  padding-left: var(--cl-page-gutter) !important;
  padding-right: var(--cl-page-gutter) !important;
}
.block-container:has(.cutterlab-panel-row) {
  padding-bottom: calc(13rem + var(--cl-footer-h)) !important;
}
[data-testid="stVerticalBlock"] { gap: 0.35rem !important; }

/* ── Header ────────────────────────────────────────────────────────────── */
[data-testid="stVerticalBlock"]:has(.cl-topnav) {
  position: sticky !important;
  top: 0 !important;
  z-index: 90 !important;
  background: rgba(255, 255, 255, 0.96) !important;
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--cl-border) !important;
  padding: 0.85rem 0 !important;
  margin: 0 0 0.5rem 0 !important;
  --cl-header-logo-h: clamp(2rem, 4.5vw, 2.875rem);
  --cl-header-nav-size: 0.9rem;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"] {
  align-items: center !important;
  justify-content: space-between !important;
  gap: 1rem !important;
  display: flex !important;
  width: 100% !important;
  min-height: var(--cl-header-logo-h) !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav) [data-testid="stElementContainer"] {
  margin: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"],
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"] {
  display: flex !important;
  flex-direction: column !important;
  justify-content: center !important;
  align-self: stretch !important;
  min-height: var(--cl-header-logo-h) !important;
  padding-top: 0 !important;
  padding-bottom: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.cl-brand-wrap),
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.cl-brand-wrap) {
  flex: 0 0 auto !important;
  min-width: max-content !important;
  width: auto !important;
  max-width: none !important;
  align-items: flex-start !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] p {
  width: auto !important;
  max-width: none !important;
  overflow: visible !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.sa-nav-actions),
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:has(.sa-nav-actions) {
  flex: 1 1 auto !important;
  width: auto !important;
  align-items: flex-end !important;
  margin-left: auto !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions) {
  align-items: flex-end !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.sa-nav-actions)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stVerticalBlock"] {
  width: 100% !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: flex-end !important;
  justify-content: center !important;
  min-height: var(--cl-header-logo-h) !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions) [data-testid="stHorizontalBlock"] {
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  justify-content: flex-end !important;
  align-items: center !important;
  gap: 1.75rem !important;
  width: 100% !important;
  max-width: 100% !important;
  margin: 0 !important;
  min-height: var(--cl-header-logo-h) !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:last-child
  > [data-testid="stVerticalBlock"],
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:last-child
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stVerticalBlock"] {
  width: 100% !important;
  align-items: flex-end !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:first-child {
  flex: 1 1 auto !important;
  min-width: 0 !important;
  width: auto !important;
}
[data-testid="stColumn"]:has(.sa-nav-actions)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:not(:first-child) {
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: max-content !important;
  align-items: center !important;
  justify-content: center !important;
  align-self: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery),
[data-testid="stColumn"]:has(.sa-nav-contact) {
  align-items: center !important;
  justify-content: center !important;
  min-width: max-content !important;
  width: auto !important;
}
[data-testid="stElementContainer"]:has(.sa-nav-actions) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:not(:has(.cl-brand-wrap)):not(:has(.sa-nav-actions)),
[data-testid="stVerticalBlock"]:has(.cl-topnav)
  > [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"]:not(:has(.cl-brand-wrap)):not(:has(.sa-nav-actions)) {
  flex: 1 1 auto !important;
  min-width: 0 !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) {
  position: relative !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) > [data-testid="stVerticalBlock"] {
  display: flex !important;
  align-items: center !important;
  min-height: var(--cl-header-logo-h) !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery),
[data-testid="stColumn"]:has(.sa-nav-contact) {
  align-items: flex-end !important;
  justify-content: center !important;
}
.cl-brand-wrap {
  display: none !important;
  height: 0 !important;
  width: 0 !important;
  overflow: hidden !important;
  position: absolute !important;
}
.sa-logo {
  font-size: var(--cl-header-logo-h);
  font-weight: 900;
  letter-spacing: -0.045em;
  color: var(--cl-text);
  margin: 0;
  padding: 0;
  line-height: 1;
  display: inline-block;
  height: var(--cl-header-logo-h);
  text-align: left;
  white-space: nowrap;
  pointer-events: none;
  user-select: none;
}
[data-testid="stColumn"]:has(.cl-brand-wrap):hover .sa-logo {
  opacity: 0.72;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) {
  position: relative !important;
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: 9rem !important;
  max-width: none !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) > [data-testid="stVerticalBlock"] {
  position: relative !important;
  width: auto !important;
  display: flex !important;
  align-items: center !important;
  min-height: var(--cl-header-logo-h) !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] p,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] div {
  width: auto !important;
  max-width: none !important;
  overflow: visible !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stElementContainer"] {
  margin: 0 !important;
  width: auto !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap)
  [data-testid="stElementContainer"]:has([data-testid="stButton"]) {
  position: absolute !important;
  inset: 0 !important;
  z-index: 2 !important;
  margin: 0 !important;
  padding: 0 !important;
  width: 100% !important;
  height: 100% !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .stButton {
  position: absolute !important;
  inset: 0 !important;
  width: 100% !important;
  height: 100% !important;
  min-height: 100% !important;
  margin: 0 !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .stButton > button,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="baseButton-tertiary"] {
  position: absolute !important;
  inset: 0 !important;
  width: 100% !important;
  height: 100% !important;
  min-height: 100% !important;
  opacity: 0 !important;
  color: transparent !important;
  font-size: 0 !important;
  line-height: 0 !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 0 !important;
  margin: 0 !important;
  cursor: pointer !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .stButton > button p,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="baseButton-tertiary"] p {
  display: none !important;
  font-size: 0 !important;
  line-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  opacity: 0 !important;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .stButton > button:hover,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="baseButton-tertiary"]:hover {
  opacity: 0 !important;
  background: transparent !important;
  border: none !important;
  color: transparent !important;
}

/* Menu navigation — liens texte */
[data-testid="stColumn"]:has(.sa-nav-gallery),
[data-testid="stColumn"]:has(.sa-nav-contact),
[data-testid="stColumn"]:has(.sa-nav-item-wrap) {
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  flex: 0 0 auto !important;
  min-width: 0 !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery),
[data-testid="stColumn"]:has(.sa-nav-contact) {
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: 0 !important;
  max-width: none !important;
}
[data-testid="stColumn"]:has(.sa-nav-contact) [data-testid="stElementContainer"],
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton {
  width: auto !important;
  max-width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-contact) [data-testid="baseButton-tertiary"] {
  margin: 0 !important;
  padding: 0 !important;
  width: auto !important;
  min-width: 0 !important;
  max-width: 100% !important;
  text-align: right !important;
}
[data-testid="stElementContainer"]:has(.sa-nav-gallery),
[data-testid="stElementContainer"]:has(.sa-nav-contact) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
.sa-nav-item-wrap {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding: 0.15rem 0;
  min-height: 2rem;
}
.sa-nav-item {
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--cl-muted);
  line-height: 1.3;
  white-space: nowrap;
}
.sa-nav-item.is-active {
  color: var(--cl-text);
  font-weight: 600;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .sa-nav-item.is-active {
  text-align: right;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  height: var(--cl-header-logo-h) !important;
  min-height: var(--cl-header-logo-h) !important;
  padding: 0 !important;
  line-height: 1 !important;
  font-size: var(--cl-header-nav-size, 0.9rem) !important;
  white-space: nowrap;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) [data-testid="stElementContainer"],
[data-testid="stColumn"]:has(.sa-nav-contact) [data-testid="stElementContainer"],
[data-testid="stColumn"]:has(.sa-nav-item-wrap) [data-testid="stElementContainer"] {
  margin: 0 !important;
  width: auto !important;
  max-width: 100% !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .stButton,
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton {
  width: auto !important;
  min-width: 0 !important;
  flex-shrink: 0 !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  height: var(--cl-header-logo-h) !important;
  min-height: var(--cl-header-logo-h) !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton > button {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: var(--cl-muted) !important;
  font-size: var(--cl-header-nav-size, 0.9rem) !important;
  font-weight: 500 !important;
  line-height: 1 !important;
  min-height: 0 !important;
  height: auto !important;
  padding: 0 !important;
  margin: 0 !important;
  white-space: nowrap !important;
  display: inline-flex !important;
  align-items: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-gallery) .stButton > button:hover,
[data-testid="stColumn"]:has(.sa-nav-contact) .stButton > button:hover,
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton > button:hover {
  background: transparent !important;
  border: none !important;
  color: var(--cl-text) !important;
}

/* ── Page d'accueil (StickerApp) ───────────────────────────────────────── */
.sa-page-head {
  margin: 1.5rem 0 2rem;
}
.sa-page-head h1 {
  font-size: 2.25rem !important;
  font-weight: 800 !important;
  letter-spacing: -0.03em !important;
  line-height: 1.15 !important;
  margin: 0 0 0.85rem 0 !important;
  padding: 0 !important;
}
.sa-lead {
  font-size: 1rem;
  line-height: 1.65;
  color: var(--cl-muted);
  margin: 0;
  text-wrap: pretty;
}

/* ── Grille outils (accueil) — colonnes égales, cartes HTML ─────────────── */
[data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] {
  gap: 0.75rem !important;
  align-items: stretch !important;
  width: 100% !important;
  flex-wrap: nowrap !important;
  margin-bottom: 0.75rem !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-tools) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card) {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
  align-self: stretch !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-start !important;
}
[data-testid="stElementContainer"]:has(.sa-gallery-grid) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(.sa-home-tools) .sa-product-card,
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-card {
  height: 11rem !important;
  min-height: 11rem !important;
  max-height: 11rem !important;
  box-sizing: border-box !important;
  display: flex !important;
  flex-direction: column !important;
  overflow: hidden !important;
  margin: 0 !important;
  pointer-events: none !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) > [data-testid="stVerticalBlock"] {
  gap: 0 !important;
  min-height: 11rem !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot):not(:has(.stButton)) > [data-testid="stVerticalBlock"] {
  justify-content: flex-start !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot):not(:has(.stButton)) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
  height: 11rem !important;
  min-height: 11rem !important;
  max-height: 11rem !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"] {
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
  margin: 0 !important;
  padding: 0 !important;
  min-height: 11rem !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.stButton) {
  position: relative !important;
  width: 100% !important;
  height: 11rem !important;
  margin: -11rem 0 0 0 !important;
  padding: 0 !important;
  z-index: 2 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton {
  width: 100% !important;
  height: 100% !important;
  margin: 0 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton > button,
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton > button p {
  width: 100% !important;
  height: 100% !important;
  min-height: 100% !important;
  max-height: none !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot) .stButton > button {
  opacity: 0 !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
  cursor: pointer !important;
}
[data-testid="stColumn"]:has(.sa-product-card-slot):has(.stButton:hover) .sa-product-card,
[data-testid="stColumn"]:has(.sa-product-card-slot):has(.stButton:focus-visible) .sa-product-card {
  border-color: var(--cl-text) !important;
  box-shadow: 0 2px 0 rgba(17, 17, 17, 0.05), 0 4px 16px rgba(17, 17, 17, 0.1) !important;
}
.sa-product-card {
  border: 1.5px solid var(--cl-border-strong);
  border-radius: var(--cl-radius);
  overflow: hidden;
  background: var(--cl-surface);
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04), 0 2px 8px rgba(17, 17, 17, 0.06);
  transition: border-color 0.15s, box-shadow 0.15s;
  cursor: pointer;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .stButton > button,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="baseButton-tertiary"],
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-item-wrap) [data-testid="baseButton-tertiary"],
[data-testid="stVerticalBlock"]:has(.cl-topnav) .stButton > button,
[data-testid="stVerticalBlock"]:has(.cl-topnav) [data-testid="baseButton-tertiary"] {
  border: none !important;
  box-shadow: none !important;
  outline: none !important;
}
.sa-product-card--soon {
  opacity: 0.5;
  cursor: default;
}
.sa-product-visual {
  height: 4.25rem;
  background: var(--cl-bg-soft);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.65rem;
}
.sa-product-visual--media {
  overflow: hidden;
  padding: 0;
  font-size: 0;
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
}
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-visual--media {
  height: 5.75rem;
}
.sa-product-title {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--cl-text);
  margin: 0;
  padding: 0.55rem 0.85rem 0.2rem;
  line-height: 1.3;
}
.sa-product-desc {
  font-size: 0.78rem;
  color: var(--cl-muted);
  margin: 0;
  padding: 0 0.85rem 0.75rem;
  line-height: 1.4;
}

@media (max-width: 768px) {
  [data-testid="stVerticalBlock"]:has(.sa-home-tools) .sa-product-card,
  [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-card {
    height: 10.5rem !important;
    min-height: 10.5rem !important;
    max-height: 10.5rem !important;
  }
  [data-testid="stColumn"]:has(.sa-product-card-slot) > [data-testid="stVerticalBlock"] {
    min-height: 10.5rem !important;
  }
  [data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
    min-height: 10.5rem !important;
  }
  [data-testid="stColumn"]:has(.sa-product-card-slot) [data-testid="stElementContainer"]:has(.stButton) {
    height: 10.5rem !important;
    margin-top: -10.5rem !important;
  }
}

/* Section exemples (accueil) */
.sa-home-examples {
  margin-top: 3rem;
  padding-top: 2rem;
  border-top: 1px solid var(--cl-border);
}
.sa-home-section-title {
  font-size: 1.125rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--cl-text);
  margin: 0 0 0.35rem;
  line-height: 1.3;
}
.sa-home-section-lead {
  font-size: 0.875rem;
  line-height: 1.55;
  color: var(--cl-muted);
  margin: 0 0 1.25rem;
}

/* ── Mode création ─────────────────────────────────────────────────────── */
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-creation-head) {
  margin-bottom: 0.25rem !important;
}
[data-testid="stColumn"]:has(.sa-back-link) button {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: var(--cl-muted) !important;
  font-size: 0.875rem !important;
  font-weight: 500 !important;
  min-height: 2rem !important;
  height: 2rem !important;
  padding: 0 !important;
  justify-content: flex-start !important;
}
[data-testid="stColumn"]:has(.sa-back-link) button:hover {
  color: var(--cl-text) !important;
  background: transparent !important;
}
.sa-creation-title {
  font-size: clamp(1.25rem, 2.2vw, 1.5rem);
  font-weight: 800;
  letter-spacing: -0.02em;
  color: var(--cl-text);
  margin: 0;
  text-align: right;
  line-height: 1.15;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-creation-head)
  [data-testid="stColumn"]:not(:has(.sa-back-link)) {
  display: flex !important;
  justify-content: flex-end !important;
  align-items: center !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-creation-head)
  [data-testid="stColumn"]:not(:has(.sa-back-link)) [data-testid="stMarkdownContainer"] {
  width: 100% !important;
  text-align: right !important;
}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage) {
  background: transparent !important;
  border: none !important;
  border-radius: 0 !important;
  padding: 1.5rem 0 !important;
  margin: 0.5rem 0 0.75rem 0 !important;
  min-height: 50vh !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload) {
  width: 100% !important;
  display: flex !important;
  justify-content: center !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  > [data-testid="stVerticalBlockBorder"],
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  > [data-testid="stVerticalBlockBorder"] {
  max-width: 26rem !important;
  width: calc(100% - 0.5rem) !important;
  margin: 0 auto !important;
  border: 1.5px solid var(--cl-border-strong) !important;
  border-radius: var(--cl-radius) !important;
  background: var(--cl-surface) !important;
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04), 0 4px 20px rgba(17, 17, 17, 0.07) !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  > [data-testid="stVerticalBlock"] {
  padding: 1.35rem 1.2rem 1.1rem !important;
  gap: 0.65rem !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stElementContainer"]:has(.sa-stage-upload) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
.cl-stage-upload-head {
  text-align: center;
  margin: 0 0 0.15rem;
}
.cl-stage-upload-title {
  font-size: 1.0625rem;
  font-weight: 700;
  margin: 0 0 0.3rem;
  letter-spacing: -0.01em;
  color: var(--cl-text);
}
.cl-stage-upload-lead {
  font-size: 0.8125rem;
  color: var(--cl-muted);
  line-height: 1.45;
  margin: 0;
}
.cl-stage-upload-foot {
  margin: 0.15rem 0 0;
  padding-top: 0.85rem;
  border-top: 1px solid var(--cl-border);
}
.cl-stage-upload-tips {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--cl-muted);
}
.cl-stage-upload-tips summary {
  cursor: pointer;
  font-weight: 500;
  color: var(--cl-muted);
  list-style: none;
  user-select: none;
  padding: 0.1rem 0;
}
.cl-stage-upload-tips summary::-webkit-details-marker {
  display: none;
}
.cl-stage-upload-tips summary::before {
  content: "▸ ";
  font-size: 0.75rem;
}
.cl-stage-upload-tips[open] summary::before {
  content: "▾ ";
}
.cl-stage-upload-tips .cutterlab-import-hint-list {
  margin: 0.45rem 0 0;
  padding-left: 1.1rem;
  line-height: 1.5;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] {
  width: 100% !important;
  max-width: none !important;
  margin: 0 !important;
  border: 1.5px dashed var(--cl-border-strong) !important;
  border-radius: var(--cl-radius-sm) !important;
  padding: 1.1rem 0.85rem !important;
  background: var(--cl-bg-soft) !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] section {
  padding: 0 !important;
  align-items: stretch !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] small,
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] {
  display: none !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] button {
  width: 100% !important;
  min-height: 2.65rem !important;
  margin: 0 !important;
  font-weight: 600 !important;
  font-size: 0.9rem !important;
  background: var(--cl-accent) !important;
  border: none !important;
  border-radius: var(--cl-radius-sm) !important;
  color: var(--cl-on-accent) !important;
  box-shadow: none !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] button:hover {
  background: var(--cl-accent-hover) !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] button p,
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] button span {
  font-size: 0 !important;
  line-height: 0 !important;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.sa-stage-upload)
  [data-testid="stFileUploader"] button::after {
  content: "Choisir un fichier";
  font-size: 0.9rem !important;
  line-height: 1.3 !important;
  font-weight: 600 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stElementContainer"]:has(.cutterlab-stage-adjust),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt) {
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-adjust)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] {
  width: 100% !important;
  max-width: 28rem !important;
  margin: 0.65rem auto 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-adjust)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"]
  .stButton > button {
  width: 100% !important;
  max-width: 28rem !important;
  margin: 0 auto !important;
  background: transparent !important;
  border: 1px dashed var(--cl-border-strong) !important;
  color: var(--cl-muted) !important;
  font-weight: 500 !important;
  font-size: 0.8125rem !important;
  min-height: 2.25rem !important;
  box-shadow: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-adjust)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"]
  .stButton > button:hover {
  border-color: var(--cl-text) !important;
  color: var(--cl-text) !important;
  background: var(--cl-bg-soft) !important;
}
.cl-stage-empty-wrap {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  min-height: 32vh;
}
.cl-stage-empty { max-width: 18rem; margin: 0 auto; }
.cl-stage-empty-visual {
  width: 3.5rem;
  height: 3.5rem;
  margin: 0 auto 1rem;
  border-radius: 50%;
  background: var(--cl-surface);
  border: 1px solid var(--cl-border);
  display: flex;
  align-items: center;
  justify-content: center;
}
.cl-stage-empty-title {
  font-size: 1.125rem;
  font-weight: 700;
  margin: 0 0 0.35rem;
  text-align: center;
  letter-spacing: -0.01em;
}
.cl-stage-empty-desc {
  font-size: 0.8125rem;
  color: var(--cl-muted);
  line-height: 1.5;
  margin: 0 auto;
  text-align: center;
  max-width: 22rem;
}
.cutterlab-stage-hint {
  text-align: center;
  color: var(--cl-muted);
  font-size: 0.8125rem;
  font-weight: 500;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stPlotlyChart"] .js-plotly-plot {
  min-height: 40vh !important;
}

/* ── Dock bas ──────────────────────────────────────────────────────────── */
.cutterlab-bottom-control-panel { display: none; }
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel) {
  position: sticky !important;
  bottom: var(--cl-footer-h) !important;
  z-index: 60 !important;
  background: rgba(255, 255, 255, 0.98) !important;
  backdrop-filter: blur(8px);
  border-top: 1px solid var(--cl-border) !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  padding: 1rem 0 1.1rem !important;
  margin: 0.75rem 0 0 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stHorizontalBlock"] {
  align-items: flex-end !important;
  gap: 0.75rem !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stWidgetLabel"] label {
  font-size: 0.6875rem !important;
  color: var(--cl-muted) !important;
  font-weight: 600 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.05em !important;
  line-height: 1.2 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .stNumberInput input,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-baseweb="select"] > div {
  min-height: var(--cl-input-h) !important;
  border-radius: var(--cl-radius-sm) !important;
  font-size: 0.9375rem !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
}

/* Taille — boutons − / + compacts autour du champ */
[data-testid="stElementContainer"]:has(.cutterlab-size-control),
[data-testid="stElementContainer"]:has(.cutterlab-size-step) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step)) {
  align-items: flex-end !important;
  gap: 0.3rem !important;
  width: 100% !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:first-child,
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:last-child {
  flex: 0 0 2.25rem !important;
  width: 2.25rem !important;
  min-width: 2.25rem !important;
  max-width: 2.25rem !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:nth-child(2) {
  flex: 1 1 0 !important;
  min-width: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] {
  margin-top: 1.85rem !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] button {
  min-height: var(--cl-input-h) !important;
  height: var(--cl-input-h) !important;
  width: 2.25rem !important;
  min-width: 2.25rem !important;
  max-width: 2.25rem !important;
  padding: 0 !important;
  font-size: 1.125rem !important;
  font-weight: 700 !important;
  line-height: 1 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  [data-testid="stNumberInput"] button,
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  [data-testid="stNumberInputStepDown"],
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  [data-testid="stNumberInputStepUp"] {
  display: none !important;
}
@media (max-width: 768px) {
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
    > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] {
    margin-top: 1.55rem !important;
  }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
    > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] > button {
    width: 2.25rem !important;
    min-width: 2.25rem !important;
    max-width: 2.25rem !important;
  }
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-hero-price { margin: 0 !important; align-items: baseline; gap: 0.65rem; }
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-hero-price .price-value {
  font-size: 1.625rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-hero-price .price-meta {
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--cl-muted);
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-panel-section-title {
  font-size: 0.6875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--cl-muted);
  margin: 0 0 0.35rem 0;
}

/* Petits détails — ligne dédiée sous les réglages, label horizontal */
[data-testid="stElementContainer"]:has(.cutterlab-fine-details-toggle) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stElementContainer"]:has([data-testid="stToggle"]) {
  margin-top: 0.35rem !important;
  max-width: 16rem !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] {
  width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] label {
  text-transform: none !important;
  letter-spacing: 0 !important;
  white-space: nowrap !important;
  font-size: 0.8125rem !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stToggle"] label[data-baseweb="checkbox"] {
  white-space: nowrap !important;
}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-section-heading {
  font-size: 0.8125rem;
  font-weight: 700;
  color: var(--cl-text);
  margin: 0;
  line-height: 1.3;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload)
  [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload)
  [data-testid="stWidgetLabel"] label {
  font-size: 0.8125rem !important;
  font-weight: 600 !important;
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  [data-testid="stElementContainer"]:has([data-testid="stDownloadButton"]) {
  margin-top: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-bottom-control-panel)
  .cutterlab-adjust-prompt [data-testid="stButton"] button {
  min-height: 2rem !important;
  font-size: 0.8125rem !important;
  font-weight: 500 !important;
  background: transparent !important;
  border: 1px dashed var(--cl-border) !important;
  color: var(--cl-muted) !important;
}

/* ── Galerie ───────────────────────────────────────────────────────────── */
[data-testid="stColumn"]:has(.cl-gallery-card) > [data-testid="stVerticalBlock"] {
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius) !important;
  padding: 0.85rem !important;
  background: var(--cl-surface) !important;
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04), 0 2px 8px rgba(17, 17, 17, 0.06) !important;
  height: 100% !important;
  box-sizing: border-box !important;
  gap: 0.5rem !important;
}
[data-testid="stElementContainer"]:has(.cl-gallery-card),
[data-testid="stElementContainer"]:has(.cl-gallery-actions) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stElementContainer"]:has(.cl-gallery-card-copy) {
  height: auto !important;
  min-height: 0 !important;
  overflow: visible !important;
  margin: 0 !important;
  padding: 0 !important;
  flex: 0 0 auto !important;
}
.cl-gallery-card-copy {
  display: flex !important;
  flex-direction: column !important;
  gap: 0.2rem !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stMarkdownContainer"]:has(.cl-gallery-card-copy) {
  margin: 0 !important;
  padding: 0 !important;
}
.cl-gallery-card-copy .cl-gallery-card-title,
.cl-gallery-card-title {
  margin: 0 !important;
  padding: 0 !important;
  font-size: 0.9375rem !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  line-height: 1.35 !important;
  display: block !important;
  position: static !important;
}
.cl-gallery-card-copy .cl-gallery-card-meta,
.cl-gallery-card-meta {
  margin: 0 !important;
  padding: 0 !important;
  font-size: 0.8125rem !important;
  color: var(--cl-muted) !important;
  line-height: 1.4 !important;
  display: block !important;
  position: static !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card) [data-testid="stImage"] {
  display: flex !important;
  justify-content: center !important;
  align-items: center !important;
  min-height: 9rem !important;
  max-height: 11rem !important;
  margin: 0 0 0.15rem 0 !important;
  background: var(--cl-bg-soft) !important;
  border-radius: var(--cl-radius-sm) !important;
  overflow: hidden !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card) [data-testid="stImage"] img {
  width: 100% !important;
  max-height: 11rem !important;
  object-fit: contain !important;
  display: block !important;
}
.cl-gallery-empty {
  text-align: center;
  padding: 3rem 1.5rem;
  background: var(--cl-bg-soft);
  border: 1px dashed var(--cl-border-strong);
  border-radius: var(--cl-radius);
  margin-bottom: 1.25rem;
}
.cl-gallery-empty p { margin: 0.25rem 0 0; color: var(--cl-muted); }
.cl-gallery-empty p strong { color: var(--cl-text); }
.cl-gallery-thumb {
  background: var(--cl-bg-soft);
  border-radius: var(--cl-radius-sm);
  padding: 2rem 1.25rem;
  text-align: center;
  font-size: 2rem;
  margin: 0 0 0.15rem 0;
  min-height: 9rem;
  display: flex;
  align-items: center;
  justify-content: center;
}
[data-testid="stColumn"]:has(.cl-gallery-card):has(.cl-gallery-actions)
  [data-testid="stHorizontalBlock"] {
  align-items: stretch !important;
  gap: 0.5rem !important;
  margin-top: 0.15rem !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card):has(.cl-gallery-actions)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  width: auto !important;
  min-width: 0 !important;
  max-width: none !important;
  display: block !important;
  visibility: visible !important;
  overflow: visible !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"]:has(.cl-gallery-actions)
  > [data-testid="stColumn"] .stButton,
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"]:has(.cl-gallery-actions)
  > [data-testid="stColumn"] [data-testid="stDownloadButton"] {
  display: block !important;
  visibility: visible !important;
  width: 100% !important;
  margin: 0 !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"]:has(.cl-gallery-actions)
  .stButton > button,
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"]:has(.cl-gallery-actions)
  .stDownloadButton > button {
  min-height: 2.25rem !important;
  height: 2.25rem !important;
  max-height: 2.25rem !important;
  font-size: 0.8125rem !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  padding: 0 0.5rem !important;
  opacity: 1 !important;
  visibility: visible !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"]:has(.cl-gallery-actions)
  > [data-testid="stColumn"]:first-child
  .stButton > button {
  background: var(--cl-accent) !important;
  border-color: var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] {
  align-items: stretch !important;
  gap: 0.5rem !important;
  margin-top: 0.15rem !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  width: auto !important;
  min-width: 0 !important;
  max-width: none !important;
  display: block !important;
  visibility: visible !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]
  .stButton,
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]
  [data-testid="stDownloadButton"] {
  display: block !important;
  visibility: visible !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card) .stButton > button,
[data-testid="stColumn"]:has(.cl-gallery-card) .stDownloadButton > button {
  background: var(--cl-surface) !important;
  border: 1.5px solid var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
  min-height: 2.25rem !important;
  height: 2.25rem !important;
  max-height: 2.25rem !important;
  width: 100% !important;
  font-weight: 600 !important;
  font-size: 0.8125rem !important;
  border-radius: var(--cl-radius-sm) !important;
  box-shadow: 0 1px 0 rgba(17, 17, 17, 0.04) !important;
  transition: background 0.15s, border-color 0.15s, box-shadow 0.15s !important;
  visibility: visible !important;
  opacity: 1 !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child
  .stButton > button {
  background: var(--cl-accent) !important;
  border-color: var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child
  .stButton > button:hover {
  background: var(--cl-accent-hover) !important;
  border-color: var(--cl-accent-hover) !important;
  color: var(--cl-on-accent) !important;
}
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child
  .stButton > button:hover,
[data-testid="stColumn"]:has(.cl-gallery-card)
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child
  .stDownloadButton > button:hover {
  background: var(--cl-surface-alt) !important;
  border-color: var(--cl-text) !important;
  color: var(--cl-text) !important;
  box-shadow: 0 2px 0 rgba(17, 17, 17, 0.05), 0 4px 12px rgba(17, 17, 17, 0.08) !important;
}
@media (max-width: 768px) {
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card):empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-gallery-card):empty {
    display: none !important;
  }
}

/* ── Footer ────────────────────────────────────────────────────────────── */
[data-testid="stElementContainer"]:has(.cl-footer),
[data-testid="stMarkdownContainer"]:has(.cl-footer) {
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: visible !important;
}
.cl-footer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  top: auto;
  width: 100%;
  z-index: 50;
  margin: 0;
  padding: 0.65rem var(--cl-page-gutter)
    calc(0.65rem + env(safe-area-inset-bottom, 0px));
  border-top: 1px solid var(--cl-border);
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(10px);
  text-align: center;
  font-size: 0.82rem;
  color: var(--cl-muted);
  box-sizing: border-box;
}
.cl-footer a {
  color: var(--cl-muted) !important;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.cl-footer a:hover { color: var(--cl-text) !important; }
.cl-footer-dot { margin: 0 0.35rem; opacity: 0.4; }

/* ── Boutons ───────────────────────────────────────────────────────────── */
.stButton > button,
.stDownloadButton > button {
  min-height: var(--cl-btn-h) !important;
  height: var(--cl-btn-h) !important;
  border-radius: var(--cl-radius-sm) !important;
  font-size: 0.9rem !important;
  font-weight: 600 !important;
}
[data-testid="stColumn"]:has(.sa-back-link) .stButton > button {
  min-height: 2rem !important;
  height: 2rem !important;
  width: auto !important;
}
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"] {
  background: var(--cl-accent) !important;
  border-color: var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover {
  background: var(--cl-accent-hover) !important;
  border-color: var(--cl-accent-hover) !important;
}

/* Dock bas — masqué tant qu'aucun dessin n'est importé (géré côté Python) */

@media (max-width: 768px) {
  .sa-page-head h1 { font-size: 1.75rem !important; }
  .sa-creation-title { text-align: right; margin-top: 0; }
  [data-testid="stVerticalBlock"]:has(.cl-topnav)
    > [data-testid="stLayoutWrapper"]
    > [data-testid="stHorizontalBlock"],
  [data-testid="stVerticalBlock"]:has(.cl-topnav)
    > [data-testid="stHorizontalBlock"] {
    gap: 0.75rem !important;
  }
  [data-testid="stColumn"]:has(.sa-nav-actions) [data-testid="stHorizontalBlock"] {
    gap: 1rem !important;
  }
  [data-testid="stColumn"]:has(.sa-nav-gallery) .stButton > button,
  [data-testid="stColumn"]:has(.sa-nav-contact) .stButton > button,
  [data-testid="stColumn"]:has(.sa-nav-gallery) .sa-nav-item.is-active {
    font-size: 0.82rem !important;
  }
}
"""
