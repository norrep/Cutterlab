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
LABEL_FINE_DETAILS = "Petits détails"
LABEL_ADJUST_DRAWING = "Ajuster le dessin"
LABEL_ADVANCED = "Détails techniques"
LABEL_VIEW_STRUCTURE = "Voir la structure"
LABEL_HIDE_STRUCTURE = "Masquer la structure"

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
}

/* ── Fond & typographie globale ─────────────────────────────────────────── */
.stApp {
  background: var(--cl-bg) !important;
  color: var(--cl-text) !important;
}
.block-container {
  padding-top: 1.25rem !important;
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
.cutterlab-header h1 {
  font-size: 1.5rem !important;
  margin: 0 0 1.25rem 0 !important;
  letter-spacing: -0.02em !important;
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
.cutterlab-tool-chips [data-testid="stButton"] button {
  min-height: 4.5rem !important;
  white-space: pre-line !important;
  line-height: 1.3 !important;
  font-weight: 600 !important;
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

/* ── Preview flottante (colonne droite desktop) ──────────────────────────── */
@media (min-width: 960px) {
  [data-testid="stHorizontalBlock"]:has(.cutterlab-preview-sticky-marker) {
    align-items: flex-start !important;
  }
  [data-testid="column"]:has(.cutterlab-preview-sticky-marker) {
    position: relative;
    align-self: stretch !important;
  }
  [data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-preview-sticky-marker) {
    position: sticky !important;
    top: max(1rem, calc(50vh - 260px)) !important;
    z-index: 30 !important;
    max-height: calc(100vh - 2rem) !important;
    overflow: visible !important;
    box-shadow: var(--cl-shadow), 0 10px 40px rgba(31, 27, 24, 0.10) !important;
  }
  [data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-preview-sticky-marker)
    [data-testid="stPlotlyChart"],
  [data-testid="stVerticalBlockBorderWrapper"]:has(.cutterlab-preview-sticky-marker)
    [data-testid="stPlotlyChart"]
    .js-plotly-plot {
    max-height: min(520px, calc(100vh - 4rem)) !important;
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
@media (max-width: 768px) {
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
