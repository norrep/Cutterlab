"""
Thème visuel et libellés pour l'interface Cutterlab.
Aucune logique géométrique — UX et wording uniquement.
"""

from __future__ import annotations

import html
from dataclasses import dataclass

# ── Étapes du parcours ───────────────────────────────────────────────────────

STEP_TITLES = (
    "Choisissez",
    "Importez",
    "Vérifiez",
    "Personnalisez",
    "Envoyez",
)


def mvp_step_progress_html(
    step_titles: tuple[str, ...],
    active_index: int,
    *,
    vertical: bool = False,
) -> str:
    """Progression MVP — HTML informatif (étapes non cliquables)."""
    clamped = max(0, min(active_index, len(step_titles) - 1))
    items: list[str] = []
    for index, title in enumerate(step_titles):
        if index < clamped:
            state = "is-done"
        elif index == clamped:
            state = "is-active"
        else:
            state = "is-upcoming"
        items.append(
            f'<li class="sa-mvp-step {state}">'
            f'<span class="sa-mvp-step-num" aria-hidden="true">{index + 1}</span>'
            f'<span class="sa-mvp-step-label">{html.escape(title)}</span>'
            "</li>"
        )
    layout = " sa-mvp-steps--vertical" if vertical else ""
    return (
        f'<nav class="sa-mvp-steps cl-stepbar{layout}" aria-label="Progression du parcours">'
        f'<ol class="sa-mvp-steps-list">{"".join(items)}</ol>'
        "</nav>"
    )

# ── Libellés personnalisation (affichés) ─────────────────────────────────────

LABEL_SIZE = "Taille"
LABEL_CUT_DEPTH = "Hauteur de découpe"
LABEL_RESISTANCE = "Solidité"
LABEL_STAMP_RELIEF = "Relief"
LABEL_STAMP_TYPE = "Empreinte"
LABEL_STAMP_HANDLE = "Poignée"
LABEL_FINE_DETAILS = "Petits détails"
LABEL_ADJUST_DRAWING = "Ajuster le dessin"
ADJUST_DRAWING_LEAD = "Cadrez la forme que vous voulez transformer en outil."
LABEL_ADJUST_DRAWING_PROMPT = (
    "Le résultat n'est pas parfait ? Ajuster le dessin"
)
LABEL_CLOSE_ADJUST_WITHOUT_VALIDATE = "Revenir sans valider"
CONTOUR_DETECTED_TITLE = "Contour détecté"
CONTOUR_DETECTED_LEAD = "Voici la forme détectée dans votre image."
CONTOUR_DETECTED_HELP = "Validez-la pour continuer, ou ajustez le cadrage."
CONTOUR_DETECTED_ADJUST_LEAD = "Ajustez le cadrage, puis continuez."
CTA_VALIDATE_CONTOUR = "Continuer avec cette forme"
LABEL_CONTOUR_SMOOTH = "Adoucir le contour"
LABEL_ADVANCED = "Détails techniques"
LABEL_VIEW_STRUCTURE = "Voir l'intérieur de l'outil"
LABEL_HIDE_STRUCTURE = "Masquer l'intérieur de l'outil"

# ── Infobulles (paramètres visibles) ─────────────────────────────────────────

HELP_SIZE = (
    "Largeur utile de l'outil en millimètres "
    "(zone de découpe ou d'empreinte, hors poignée)."
)
HELP_SIZE_MVP = (
    "Largeur utile de l'outil en millimètres "
    "(zone de découpe ou d'empreinte)."
)
HELP_CUT_DEPTH = "Profondeur de la partie qui s'enfonce dans la pâte."
HELP_RESISTANCE = (
    "Légère : paroi fine et souple. Standard : usage courant. "
    "Renforcée : paroi plus épaisse et renforts internes plus marqués."
)
# Réservé au mode hors MVP — ne pas afficher en MVP (voir app._cutter_solidity_ui_enabled).
HELP_STAMP_RELIEF = "Hauteur du motif en relief imprimé dans la terre."
HELP_STAMP_HANDLE = "Largeur de la poignée que vous tenez pour presser le tampon."
# Réservé au mode hors MVP — ne pas afficher en MVP (voir app._stamp_handle_ui_enabled).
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

# ── Galerie « Mes projets » ──────────────────────────────────────────────────
# Affichées seulement si config.projects_public_enabled() (hors MVP).
# GALLERY_ACTION_DOWNLOAD / GALLERY_READY_TO_PRINT : aussi public_stl_download_enabled().

GALLERY_LEAD = "Retrouvez vos créations, rééditez-les ou commandez-les à nouveau."
GALLERY_CTA_NEW = "Nouvelle création"
GALLERY_CTA_START = "Créer mon premier outil"
GALLERY_EMPTY_TITLE = "Vos outils apparaîtront ici"
GALLERY_EMPTY_BODY = (
    "Retrouvez vos créations, rééditez-les ou commandez-les à nouveau."
)
GALLERY_LOAD_ERROR_TITLE = "Impossible de charger vos projets"
GALLERY_LOAD_ERROR_BODY = (
    "Réessayez dans un instant ou commencez une nouvelle création."
)
GALLERY_STATUS_SAVED = "Enregistré"
GALLERY_STATUS_ORDERED = "Commande envoyée"
GALLERY_ACTION_EDIT = "Rééditer"
# Libellés téléchargement public — affichés seulement si config.public_stl_download_enabled()
# (voir audit 1.3.1 dans app.py : _render_stl_download, _render_gallery_card, _gallery_card_html)
GALLERY_ACTION_DOWNLOAD = "Télécharger"
GALLERY_READY_TO_PRINT = "Prêt à imprimer"
LABEL_DOWNLOAD_PRINT = "Télécharger pour imprimer"
PROJECTS_DISABLED_MSG = (
    "Les projets sauvegardés arriveront dans une prochaine version. "
    "Pour cette version de test, créez un nouvel outil ou contactez-nous."
)
PROJECTS_DISABLED_CTA = "Créer un outil"
# Alias — compatibilité imports existants
PROJECTS_UNAVAILABLE_MSG = PROJECTS_DISABLED_MSG

# ── Page Créer ───────────────────────────────────────────────────────────────

CREATE_PAGE_TITLE = "Créez un emporte-pièce ou un tampon sur mesure"
CREATE_PAGE_LEAD = (
    "Importez un dessin, vérifiez le contour détecté, personnalisez votre outil, "
    "puis envoyez une demande de commande. Chaque demande est vérifiée manuellement "
    "avant fabrication."
)
CREATE_MVP_BANNER_MSG = (
    "Version de test — vérification manuelle avant fabrication, sans paiement maintenant."
)
CREATE_HOW_IT_WORKS_TITLE = "Comment ça marche ?"
CREATE_HOW_IT_WORKS_STEPS = (
    "Choisissez un emporte-pièce ou un tampon.",
    "Importez un dessin, une photo ou un SVG.",
    "Vérifiez le contour détecté.",
    "Ajustez la taille et les options utiles.",
    "Envoyez une demande : nous vérifions le dessin et préparons la fabrication en interne.",
)
CREATE_TOOLS_AVAILABLE_LABEL = "Disponibles maintenant"
CREATE_TOOLS_SOON_LABEL = "Bientôt"
TOOL_SOON_UNAVAILABLE_MSG = "Disponible dans une prochaine version."
CREATE_EXAMPLES_SECTION_LEAD = (
    "Essayez un dessin type pour voir le résultat, ou partez de votre propre fichier."
)
EXAMPLE_CARD_CTA = "Essayer"

PREVIEW_STATUS_PREPARING = "Préparation du dessin…"
PREVIEW_STATUS_GENERATING = "Génération de l'aperçu 3D…"
PREVIEW_STATUS_READY = (
    "Aperçu prêt — vérifiez la forme avant d'envoyer votre demande."
)

ERROR_MSG_GENERIC = "Une erreur est survenue. Essayez à nouveau."
ERROR_MSG_MISSING_GENERATION_SUMMARY = (
    "L'aperçu n'est plus disponible. Relancez la génération avant d'envoyer "
    "votre demande."
)
ERROR_MSG_NOT_IMPLEMENTED = "Cette action n'est pas encore disponible."
ERROR_MSG_GENERATION_FAILED = (
    "La génération a échoué. Essayez avec un dessin plus simple ou une image "
    "plus nette. Si le problème persiste, contactez-nous."
)

ORDER_CTA_LABEL = "Envoyer une demande de commande"
ORDER_DIALOG_TITLE = "Demande de commande"
ORDER_DIALOG_TRUST_LINE = (
    "Nous vérifions votre fichier avant fabrication. Aucun paiement maintenant."
)
ORDER_DIALOG_FOLLOWUP = (
    "Si un ajustement est nécessaire, nous vous recontactons par e-mail."
)
ORDER_DIALOG_LEAD = ORDER_DIALOG_TRUST_LINE
ORDER_PRICE_DISCLAIMER = (
    "Estimation indicative — aucun paiement n'est demandé maintenant."
)
ORDER_CONFIRMED_MSG = (
    "Merci ! Votre demande a bien été envoyée. "
    "Nous vous recontactons par e-mail après vérification de votre fichier."
)
ORDER_CONFIRMED_EMAIL_FALLBACK = (
    "Votre demande est enregistrée — nous vous recontactons par e-mail "
    "après vérification de votre fichier."
)
ORDER_NEW_TOOL_CTA = "Créer un nouvel outil"
ORDER_MVP_VERIFY_LEAD = (
    "Chaque demande est vérifiée manuellement avant fabrication."
)
ORDER_MVP_FOLLOWUP_LEAD = (
    "Si votre dessin pose problème, nous vous recontactons avant fabrication."
)
ORDER_MVP_DOCK_TRUST_HINT = "Fichier vérifié avant fabrication."
ORDER_MVP_DOCK_TRUST_MAIN = (
    "Demande vérifiée manuellement. Aucun paiement maintenant."
)
ORDER_MVP_DOCK_TRUST_SUB = ORDER_MVP_FOLLOWUP_LEAD
ORDER_MVP_TRUST_MSG = (
    "Chaque demande est vérifiée manuellement avant fabrication. "
    "Si votre dessin pose problème, nous vous recontactons avant impression. "
    "Aucun paiement n'est demandé maintenant."
)
PREVIEW_STATUS_READY_MVP = PREVIEW_STATUS_READY

RESISTANCE_OPTIONS = ("Légère", "Standard", "Renforcée")
CUT_DEPTH_OPTIONS = ("Faible", "Standard", "Profonde")

RESISTANCE_TO_SOLIDITY = {
    "Légère": "Fine",
    "Standard": "Standard",
    "Renforcée": "Renforcée",
}


def help_size_text(*, mvp_mode: bool) -> str:
    """Infobulle Taille — sans mention de poignée en MVP."""
    return HELP_SIZE_MVP if mvp_mode else HELP_SIZE


def preview_status_ready_text(*, mvp_mode: bool) -> str:
    """Message aperçu prêt — orienté demande de commande en MVP."""
    return PREVIEW_STATUS_READY_MVP if mvp_mode else PREVIEW_STATUS_READY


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
@import url("https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap");

:root {
  --cl-bg: #FAF8F5;
  --cl-bg-soft: #F3EFEA;
  --cl-bg-rgb: 250, 248, 245;
  --cl-bg-veil: rgba(var(--cl-bg-rgb), 0.96);
  --cl-bg-veil-solid: rgba(var(--cl-bg-rgb), 0.98);
  --cl-surface: #FDFCFA;
  --cl-surface-alt: #F3EFEA;
  --cl-text: #1C1917;
  --cl-muted: #78716C;
  --cl-accent: #1C1917;
  --cl-accent-soft: rgba(28, 25, 23, 0.06);
  --cl-accent-hover: #44403C;
  --cl-on-accent: #FFFFFF;
  --cl-border: #E7E2DC;
  --cl-border-strong: #D6D0C8;
  /* Typographie — échelle Phase 11.2A */
  --cl-text-xs: 0.75rem;
  --cl-text-sm: 0.8125rem;
  --cl-text-md: 0.875rem;
  --cl-text-lg: 1rem;
  --cl-text-xl: 1.125rem;
  --cl-text-2xl: 2rem;
  --cl-line-height-body: 1.55;
  --cl-line-height-tight: 1.35;
  --cl-line-height-heading: 1.15;
  /* Espacement — échelle Phase 11.2A */
  --cl-space-1: 0.25rem;
  --cl-space-2: 0.5rem;
  --cl-space-3: 0.75rem;
  --cl-space-4: 1rem;
  --cl-space-5: 1.25rem;
  --cl-space-6: 1.5rem;
  --cl-space-8: 2rem;
  /* Composants — coque commune (Phase 11.3) */
  --cl-card-padding: var(--cl-space-4);
  --cl-panel-padding: var(--cl-space-4);
  --cl-button-height: var(--cl-btn-h);
  --cl-footer-clearance: var(--cl-page-clearance);
  --cl-page-max-width: var(--cl-page-max);
  --cl-border-width: 1.5px;
  --cl-card-border: var(--cl-border-width) solid var(--cl-border-strong);
  --cl-notice-padding: var(--cl-space-2) var(--cl-space-3);
  --cl-notice-padding-compact: 0.3rem 0.65rem;
  --cl-notice-radius: var(--cl-radius-sm);
  --cl-section-gap: var(--cl-space-5);
  --cl-grid-gap: var(--cl-space-3);
  --cl-stage-padding: var(--cl-space-5);
  --cl-header-nav-size: var(--cl-text-md);
  /* Rayons — échelle Phase 11.2A (--cl-radius = alias md) */
  --cl-radius-sm: 6px;
  --cl-radius-md: 8px;
  --cl-radius-lg: 12px;
  --cl-radius-xl: 16px;
  --cl-radius: var(--cl-radius-md);
  --cl-shadow: none;
  --cl-shadow-md: 0 4px 24px rgba(28, 25, 23, 0.06);
  --cl-shadow-card: 0 1px 0 rgba(28, 25, 23, 0.035), 0 2px 10px rgba(28, 25, 23, 0.05);
  --cl-shadow-card-hover: 0 4px 0 rgba(28, 25, 23, 0.03), 0 12px 28px rgba(28, 25, 23, 0.08);
  --cl-visual-gradient: linear-gradient(180deg, var(--cl-bg-soft) 0%, var(--cl-surface) 100%);
  --cl-visual-gradient-hover: linear-gradient(180deg, var(--cl-accent-soft) 0%, var(--cl-surface) 100%);
  --cl-shadow-dock-up: 0 -6px 24px rgba(28, 25, 23, 0.07), 0 -1px 0 rgba(28, 25, 23, 0.04);
  --cl-z-content: 0;
  --cl-z-footer: 1000;
  --cl-z-dock: 1010;
  --cl-z-topnav: 1020;
  --cl-workspace-max: 100%;
  --cl-btn-h: 2.75rem;
  --cl-btn-h-compact: 2.5rem;
  --cl-btn-reset-size: 2.75rem;
  --cl-btn-radius: var(--cl-radius-sm);
  --cl-btn-font-size: var(--cl-text-md);
  --cl-btn-font-weight: 600;
  --cl-btn-padding-x: 1rem;
  --cl-btn-transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease;
  --cl-input-h: 2.75rem;
  --cl-nav-h: 2.5rem;
  --cl-page-max: 1140px;
  --cl-page-gutter: 1.25rem;
  --cl-header-height: 3.75rem;
  --cl-footer-h: 2.75rem;
  /* Clearance page — espace au-dessus du footer fixe (Phase 11.2C) */
  --cl-clearance-base: 2.5rem;
  --cl-clearance-dock: 13rem;
  --cl-clearance-adjust: 6.5rem;
  --cl-clearance-adjust-mobile: 7.5rem;
  --cl-safe-bottom: env(safe-area-inset-bottom, 0px);
  --cl-page-clearance: calc(var(--cl-clearance-base) + var(--cl-footer-h) + var(--cl-safe-bottom));
  --cl-page-clearance-dock: calc(var(--cl-clearance-dock) + var(--cl-footer-h) + var(--cl-safe-bottom));
  --cl-page-clearance-adjust: calc(var(--cl-clearance-adjust) + var(--cl-footer-h) + var(--cl-safe-bottom));
  --cl-page-clearance-adjust-mobile: calc(var(--cl-clearance-adjust-mobile) + var(--cl-footer-h) + var(--cl-safe-bottom));
  --cl-viewport-min: 100dvh;
  --cl-shell-min-height: calc(var(--cl-viewport-min) - var(--cl-safe-bottom));
  --cl-gallery-card-h: 13rem;
  --cl-platform-card-body-h: 11rem;
  --cl-font: "Inter", "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
  /* Alertes Streamlit — teintes alignées palette */
  --cl-alert-success-bg: rgba(34, 120, 80, 0.08);
  --cl-alert-success-border: rgba(34, 120, 80, 0.28);
  --cl-alert-success-text: #1a5c40;
  --cl-alert-error-bg: rgba(185, 55, 45, 0.08);
  --cl-alert-error-border: rgba(185, 55, 45, 0.28);
  --cl-alert-error-text: #8f2f28;
  --cl-alert-warning-bg: rgba(180, 120, 30, 0.1);
  --cl-alert-warning-border: rgba(180, 120, 30, 0.32);
  --cl-alert-warning-text: #7a5418;
  --cl-alert-info-bg: var(--cl-accent-soft);
  --cl-alert-info-border: var(--cl-border-strong);
  --cl-alert-info-text: var(--cl-text);
}

/*
 * Rôles typographiques (Phase 11.2A)
 * - Titre page     : .sa-page-head h1
 * - Titre section  : .cutterlab-step-desktop h3, .sa-shop-category-title
 * - Titre carte    : .cl-stage-upload-title, .cl-stage-contour-validation-title
 * - Corps          : .sa-lead, body par défaut (--cl-text-lg)
 * - Texte d'aide   : .cl-correction-hint, [data-testid="stCaptionContainer"]
 * - Microcopy      : .cl-stage-upload-formats, .cutterlab-panel-title
 * - Footer         : .cl-footer
 */

/* ── Design system global (Phase 11.3) ─────────────────────────────────── */
h2 {
  font-size: var(--cl-text-xl) !important;
  font-weight: 700 !important;
  line-height: var(--cl-line-height-heading) !important;
  color: var(--cl-text) !important;
  margin: 0 0 var(--cl-space-3) 0 !important;
}
h3 {
  font-size: var(--cl-text-lg) !important;
  font-weight: 700 !important;
  line-height: var(--cl-line-height-tight) !important;
  color: var(--cl-text) !important;
}

/* Cartes — coque commune (Créer, exemples, galerie, import, outils) */
.sa-product-card,
.sa-platform-card,
.cutterlab-tool-card,
.cutterlab-product-card,
.cl-gallery-card,
.cutterlab-import-hint,
.cutterlab-svg-preview {
  border: var(--cl-card-border);
  border-radius: var(--cl-radius-md);
  background: var(--cl-surface);
  box-shadow: var(--cl-shadow-card);
  box-sizing: border-box;
}

/* ── Notices / messages d'état (système global) ─────────────────────────── */
.cl-notice {
  box-sizing: border-box;
  margin: 0;
  padding: var(--cl-notice-padding);
  border: 1px solid var(--cl-border);
  border-radius: var(--cl-notice-radius);
  background: var(--cl-accent-soft);
  font-size: var(--cl-text-sm);
  line-height: var(--cl-line-height-tight);
  color: var(--cl-muted);
}
.cl-notice p,
.cl-notice span {
  margin: 0;
}
.cl-notice--compact {
  padding: var(--cl-notice-padding-compact);
  font-size: var(--cl-text-xs);
  line-height: 1.35;
  font-weight: 500;
  border-color: color-mix(in srgb, var(--cl-border) 88%, transparent);
  background: color-mix(in srgb, var(--cl-surface) 90%, var(--cl-accent-soft) 10%);
}
.cl-notice--center {
  text-align: center;
  margin-inline: auto;
}
.cl-notice--fit {
  display: block;
  width: fit-content;
  max-width: 100%;
}
.cl-notice--muted {
  color: var(--cl-muted);
}
.cl-notice--inline {
  display: inline-block;
  padding: 0;
  border: none;
  background: transparent;
  font-size: var(--cl-text-xs);
  line-height: 1.35;
  font-weight: 500;
  color: var(--cl-muted);
}
.cl-notice--success {
  border-color: var(--cl-alert-success-border);
  background: var(--cl-alert-success-bg);
  color: var(--cl-alert-success-text);
}
.cl-notice--warning {
  border-color: var(--cl-alert-warning-border);
  background: var(--cl-alert-warning-bg);
  color: var(--cl-alert-warning-text);
}
.cl-notice--error {
  border-color: var(--cl-alert-error-border);
  background: var(--cl-alert-error-bg);
  color: var(--cl-alert-error-text);
}

/* Encarts legacy — composent .cl-notice dans le HTML */
.sa-mvp-banner,
.sa-create-how-it-works,
.cl-mvp-order-trust,
.cl-projects-disabled-fallback,
.cl-projects-unavailable,
.cl-stage-preview-ready,
.cl-gallery-empty,
.cl-gallery-notice,
.cl-stage-shape-issue {
  box-sizing: border-box;
  font-size: var(--cl-text-sm);
  line-height: var(--cl-line-height-body);
  color: var(--cl-muted);
}
.cl-stage-shape-issue--error,
.cl-gallery-notice--error {
  border-color: var(--cl-alert-error-border);
  background: var(--cl-alert-error-bg);
  color: var(--cl-alert-error-text);
}

/* Typographie cartes — titres / descriptions homogènes */
.sa-product-title,
.cutterlab-tool-title,
.cl-gallery-card-title {
  font-size: var(--cl-text-md);
  font-weight: 700;
  color: var(--cl-text);
  line-height: var(--cl-line-height-tight);
}
.sa-product-desc,
.cutterlab-tool-desc,
.cl-gallery-card-meta,
.cl-gallery-action-hint {
  font-size: var(--cl-text-sm);
  color: var(--cl-muted);
  line-height: var(--cl-line-height-body);
}
.sa-home-section-title,
.cutterlab-product-card h4 {
  font-size: var(--cl-text-xl);
  font-weight: 700;
  color: var(--cl-text);
  line-height: var(--cl-line-height-heading);
}

/* Panels création — padding et radius unifiés */
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group):not(:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel) {
  padding: var(--cl-panel-padding) !important;
  border-radius: var(--cl-radius-md) !important;
  box-sizing: border-box !important;
}

/* Espacement sections marketing */
.sa-page-head,
[data-testid="stVerticalBlock"]:has(.sa-create-tools-available),
[data-testid="stVerticalBlock"]:has(.sa-home-examples) {
  margin-bottom: var(--cl-section-gap);
}

/* ── Fond & typographie globale ─────────────────────────────────────────── */
html,
body {
  background-color: var(--cl-bg) !important;
  font-family: var(--cl-font) !important;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  min-height: var(--cl-viewport-min) !important;
  height: auto !important;
}
.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > section,
[data-testid="stAppViewContainer"] > section > div,
.block-container {
  background-color: var(--cl-bg) !important;
}
.stApp {
  background: var(--cl-bg) !important;
  color: var(--cl-text) !important;
  font-family: var(--cl-font) !important;
}
header[data-testid="stHeader"] {
  display: none !important;
}
[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"] {
  display: none !important;
}
.block-container {
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"] {
  gap: var(--cl-space-2) !important;
}
[data-testid="stHorizontalBlock"] {
  gap: var(--cl-space-2) !important;
}
.stApp p, .stApp li, .stApp span, .stApp label,
.stMarkdown p, .stMarkdown span {
  color: inherit;
  line-height: var(--cl-line-height-body);
}
h1, h2, h3, h4, h5, h6 {
  color: var(--cl-text) !important;
  font-weight: 700 !important;
}
h1 {
  letter-spacing: -0.025em !important;
  font-size: var(--cl-text-2xl) !important;
  line-height: var(--cl-line-height-heading) !important;
}
[data-testid="stWidgetLabel"] p,
[data-testid="stWidgetLabel"] label,
.stSelectbox label, .stNumberInput label,
.stTextInput label, .stCheckbox label {
  color: var(--cl-text) !important;
  font-weight: 600 !important;
  font-size: var(--cl-text-md) !important;
}
[data-testid="stCaptionContainer"],
.stCaption, [data-testid="stMarkdownContainer"] small {
  color: var(--cl-muted) !important;
  font-size: var(--cl-text-sm) !important;
  line-height: var(--cl-line-height-tight) !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary p {
  color: var(--cl-text) !important;
  font-weight: 600 !important;
  font-size: var(--cl-text-md) !important;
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
  font-size: var(--cl-text-lg);
  font-weight: 400;
  color: var(--cl-muted);
  margin: 0;
  line-height: var(--cl-line-height-tight);
}
.cutterlab-panel-title {
  font-size: var(--cl-text-xs);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--cl-muted);
  margin: 0 0 var(--cl-space-3) 0;
}
.cutterlab-panel {
  padding: 0.15rem 0;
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
  font-size: var(--cl-text-md);
  color: var(--cl-muted);
}
.cutterlab-hero-price .price-disclaimer {
  display: block;
  margin-top: var(--cl-space-1);
  font-size: var(--cl-text-xs);
  font-weight: 500;
  line-height: 1.35;
  color: var(--cl-muted);
}
.cutterlab-adjust-prompt {
  display: none !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-stage-preview-controls)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] .stButton > button,
[data-testid="stVerticalBlock"]:has(.cutterlab-adjust-prompt)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] .stButton > button {
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  color: var(--cl-text) !important;
  font-weight: var(--cl-btn-font-weight) !important;
  font-size: var(--cl-text-sm) !important;
  min-height: var(--cl-btn-h-compact) !important;
  height: auto !important;
  border-radius: var(--cl-btn-radius) !important;
  padding: 0 var(--cl-space-3) !important;
  box-shadow: none !important;
  transition: var(--cl-btn-transition) !important;
  white-space: normal !important;
  line-height: 1.35 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-stage-preview-controls)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] .stButton > button:hover,
[data-testid="stVerticalBlock"]:has(.cutterlab-adjust-prompt)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] .stButton > button:hover {
  border-color: var(--cl-accent) !important;
  color: var(--cl-accent) !important;
  background: var(--cl-accent-soft) !important;
}
/* Resserre l'écart entre « Commander » et « Télécharger » dans le dock bas uniquement. */
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stElementContainer"]:has([data-testid="stDownloadButton"]) {
  margin-top: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-btn-primary {
  margin: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
  + [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions)
  + [data-testid="stHorizontalBlock"] {
  display: grid !important;
  grid-template-columns: minmax(0, 1.5fr) minmax(min(100%, 23.75rem), 0.85fr) !important;
  align-items: stretch !important;
  gap: 0.625rem !important;
  width: 100% !important;
  margin: 0 !important;
  padding: 0.75rem 0 0 0 !important;
  border-top: 1px solid var(--cl-border) !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  width: 100% !important;
  min-width: 0 !important;
  max-width: none !important;
  flex: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-final-price-card)
  > [data-testid="stColumn"]:has(.cl-final-price-card),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-final-price-card) {
  flex: none !important;
  min-width: 0 !important;
  display: flex !important;
  align-items: center !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cl-final-cta-card),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
  display: flex !important;
  flex-direction: column !important;
  align-items: stretch !important;
  justify-content: center !important;
  flex: none !important;
  min-width: 0 !important;
  width: 100% !important;
  gap: var(--cl-space-2) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stColumn"]:has(.cl-final-cta-card) [data-testid="stElementContainer"]:has(.cl-panel-cta-zone),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stColumn"]:has(.cl-final-cta-button) [data-testid="stElementContainer"]:has(.cutterlab-panel-action-btn) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stColumn"]:has(.cl-final-cta-card) .stButton,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stColumn"]:has(.cl-final-cta-button) .stButton {
  width: 100% !important;
  max-width: none !important;
  margin: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stColumn"]:has(.cl-final-cta-card) .stButton > button[kind="primary"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stColumn"]:has(.cl-final-cta-button) .stButton > button[kind="primary"] {
  min-height: 3.125rem !important;
  height: auto !important;
  padding: 0.75rem 1.25rem !important;
  font-size: var(--cl-text-md) !important;
  font-weight: 700 !important;
  letter-spacing: -0.01em !important;
  width: 100% !important;
  max-width: 100% !important;
  white-space: nowrap !important;
  line-height: 1.25 !important;
  box-shadow: 0 2px 10px rgba(28, 25, 23, 0.1) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stDownloadButton"] > button {
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .stButton > button[kind="primary"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .stButton > button[data-testid="baseButton-primary"] {
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  visibility: visible !important;
  opacity: 1 !important;
  width: 100% !important;
  white-space: nowrap !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-stl-download) {
  display: none !important;
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-order-action) {
  display: none !important;
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-panel-download-btn),
[data-testid="stElementContainer"]:has(.cutterlab-panel-action-btn),
[data-testid="stElementContainer"]:has(.cutterlab-panel-price) {
  display: none !important;
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stFileUploader"] {
  border: 1.5px dashed var(--cl-border-strong) !important;
  border-radius: var(--cl-radius-md) !important;
  background: var(--cl-surface) !important;
}

/* ── Séparation entre étapes ─────────────────────────────────────────────── */
.cutterlab-step-rule {
  margin: 2.25rem 0 1.35rem 0;
  height: 0;
  border: none;
  border-top: 1px solid var(--cl-border);
}

/* ── Cartes de contenu ───────────────────────────────────────────────────── */
.cutterlab-step-desktop h3 {
  font-size: var(--cl-text-xl) !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  margin: 0 0 var(--cl-space-1) 0 !important;
  padding: 0 !important;
  line-height: var(--cl-line-height-heading) !important;
}
.cutterlab-step-sub {
  color: var(--cl-muted) !important;
  font-size: var(--cl-text-lg);
  margin: 0 0 var(--cl-space-5) 0;
  line-height: var(--cl-line-height-tight);
}

/* ── Boutons — système unifié (Phase 11.2B) ─────────────────────────────── */
/*
 * Niveaux :
 * - primary   : button[kind="primary"] / baseButton-primary
 * - secondary : button par défaut / baseButton-secondary
 * - tertiary  : .cutterlab-btn-tertiary (+ .is-active)
 * - compact   : .cutterlab-adjust-prompt, [data-testid="stColumn"]:has(.sa-back-link)
 * - reset     : .cutterlab-param-reset (+ --compact)
 * - nav       : .sa-nav-item-wrap (lien texte, sans cadre)
 * - card      : .cutterlab-tool-grid (cartes outil)
 */

/* Base — secondary */
.stButton > button,
.stDownloadButton > button,
.stLinkButton > a,
[data-testid="stFormSubmitButton"] button,
[data-testid="baseButton-secondary"],
[data-testid="stBaseButton-secondary"] {
  min-height: var(--cl-btn-h) !important;
  height: auto !important;
  border-radius: var(--cl-btn-radius) !important;
  font-family: var(--cl-font) !important;
  font-size: var(--cl-btn-font-size) !important;
  font-weight: var(--cl-btn-font-weight) !important;
  line-height: 1.3 !important;
  padding: 0 var(--cl-btn-padding-x) !important;
  border: var(--cl-card-border) !important;
  background: var(--cl-surface) !important;
  color: var(--cl-text) !important;
  box-shadow: none !important;
  transition: var(--cl-btn-transition) !important;
}
.stButton > button:hover,
.stDownloadButton > button:hover,
.stLinkButton > a:hover,
[data-testid="stFormSubmitButton"] button:hover,
[data-testid="baseButton-secondary"]:hover,
[data-testid="stBaseButton-secondary"]:hover {
  background: var(--cl-surface-alt) !important;
  border-color: var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
}

/* Primary */
.stButton > button[kind="primary"],
.stButton > button[data-testid="baseButton-primary"],
.stButton > button[data-testid="stBaseButton-primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"],
[data-testid="stFormSubmitButton"] button[data-testid="baseButton-primary"],
[data-testid="stFormSubmitButton"] button[data-testid="stBaseButton-primary"],
.stLinkButton > a[kind="primary"],
[data-testid="stLinkButton"] a[kind="primary"] {
  background: var(--cl-accent) !important;
  border-color: var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="baseButton-primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover,
[data-testid="stFormSubmitButton"] button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] button[data-testid="baseButton-primary"]:hover,
[data-testid="stFormSubmitButton"] button[data-testid="stBaseButton-primary"]:hover,
.stLinkButton > a[kind="primary"]:hover,
[data-testid="stLinkButton"] a[kind="primary"]:hover {
  background: var(--cl-accent-hover) !important;
  border-color: var(--cl-accent-hover) !important;
  color: var(--cl-on-accent) !important;
}

/* Disabled */
.stButton > button:disabled,
.stDownloadButton > button:disabled,
.stLinkButton > a:disabled,
[data-testid="stFormSubmitButton"] button:disabled {
  opacity: 0.45 !important;
  cursor: not-allowed !important;
}

/* Tertiary — secondaire compact */
.cutterlab-btn-tertiary [data-testid="stButton"] button {
  min-height: var(--cl-btn-h-compact) !important;
  height: auto !important;
  font-size: var(--cl-btn-font-size) !important;
  font-weight: var(--cl-btn-font-weight) !important;
  border-radius: var(--cl-btn-radius) !important;
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  color: var(--cl-text) !important;
  transition: var(--cl-btn-transition) !important;
}
.cutterlab-btn-tertiary.is-active [data-testid="stButton"] button {
  border-color: var(--cl-accent) !important;
  color: var(--cl-accent) !important;
  background: var(--cl-surface) !important;
}

/* Compact — retour, prompts discrets */
[data-testid="stColumn"]:has(.sa-back-link) .stButton > button {
  min-height: var(--cl-btn-h-compact) !important;
  height: auto !important;
  width: auto !important;
  font-size: var(--cl-text-sm) !important;
  padding: 0 var(--cl-space-3) !important;
}

/* Reset ↺ — aligné via flex-end sur .cutterlab-param-row */
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) {
  align-items: flex-end !important;
  gap: var(--cl-space-2) !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) > [data-testid="stColumn"]:first-child {
  flex: 1 1 0 !important;
  min-width: 0 !important;
  width: auto !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) > [data-testid="stColumn"]:last-child {
  flex: 0 0 var(--cl-btn-reset-size) !important;
  width: var(--cl-btn-reset-size) !important;
  min-width: var(--cl-btn-reset-size) !important;
  max-width: var(--cl-btn-reset-size) !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-end !important;
  align-self: stretch !important;
}
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stSlider"],
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row) [data-testid="stSlider"] > div {
  width: 100% !important;
}
.cutterlab-param-reset [data-testid="stButton"],
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row)
  [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin: 0 !important;
  margin-top: 0 !important;
  width: 100% !important;
  max-width: var(--cl-btn-reset-size) !important;
  flex: 0 0 auto !important;
}
.cutterlab-param-reset [data-testid="stButton"] button,
[data-testid="stHorizontalBlock"]:has(.cutterlab-param-row)
  [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] button {
  min-height: var(--cl-btn-reset-size) !important;
  height: var(--cl-btn-reset-size) !important;
  width: var(--cl-btn-reset-size) !important;
  min-width: var(--cl-btn-reset-size) !important;
  max-width: var(--cl-btn-reset-size) !important;
  padding: 0 !important;
  font-size: var(--cl-text-lg) !important;
  line-height: 1 !important;
  border-radius: var(--cl-btn-radius) !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
}

/* Tunnel principal — validation contour, ajustement, commande */
[data-testid="stVerticalBlock"]:has(.cl-contour-validation-actions)
  .stButton > button,
[data-testid="stVerticalBlock"]:has(.cl-stage-contour-validation-actions)
  .stButton > button,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-footer)
  .stButton > button,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .stButton > button,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stDownloadButton"] > button {
  min-height: var(--cl-btn-h) !important;
  font-size: var(--cl-btn-font-size) !important;
  border-radius: var(--cl-btn-radius) !important;
}

/* Marqueurs HTML — spans invisibles (évite les divs ouverts autour des widgets) */
[data-testid="stElementContainer"]:has(.cutterlab-crop-focus),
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
  font-size: var(--cl-text-sm) !important;
  font-weight: 500 !important;
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-structure-toggle) [data-testid="stToggle"] label[data-baseweb="checkbox"] {
  font-size: var(--cl-text-sm);
}

[data-testid="stVerticalBlock"]:has(.cutterlab-technical-details-marker)
  [data-testid="stExpander"] {
  margin: 0.35rem 0 0 !important;
  border: none !important;
  background: transparent !important;
  box-shadow: none !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-technical-details-marker)
  [data-testid="stExpander"] summary {
  font-size: var(--cl-text-sm) !important;
  font-weight: 600 !important;
  color: var(--cl-muted) !important;
  padding: 0.35rem 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-technical-details-marker)
  [data-testid="stExpander"] summary:hover {
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-technical-details-marker)
  [data-testid="stExpanderDetails"] {
  padding: 0.15rem 0 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-technical-details-marker)
  [data-testid="stExpanderDetails"] [data-testid="stToggle"] [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(.cutterlab-technical-details-marker)
  [data-testid="stExpanderDetails"] [data-testid="stToggle"] [data-testid="stWidgetLabel"] label {
  font-size: var(--cl-text-sm) !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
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
  border-radius: var(--cl-radius-md) !important;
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
  font-weight: var(--cl-btn-font-weight) !important;
  font-size: var(--cl-text-sm) !important;
  border-radius: var(--cl-btn-radius) !important;
  color: var(--cl-text) !important;
  cursor: pointer !important;
  transition: var(--cl-btn-transition) !important;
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
  margin: 0;
}
.cutterlab-tool-desc {
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.cutterlab-tool-badge {
  display: inline-block;
  font-size: var(--cl-text-xs);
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
.cutterlab-import-hint {
  margin: 0 0 var(--cl-space-3) 0;
  padding: var(--cl-notice-padding);
  background: var(--cl-surface-alt);
}
.cutterlab-import-hint-title {
  font-size: var(--cl-text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--cl-muted);
  margin: 0 0 var(--cl-space-2) 0;
}
.cutterlab-import-hint-list {
  margin: 0;
  padding-left: 1.1rem;
  font-size: var(--cl-text-sm);
  color: var(--cl-muted);
  line-height: var(--cl-line-height-tight);
}
.cutterlab-import-hint-list li + li {
  margin-top: var(--cl-space-1);
}
.cutterlab-import-formats {
  font-size: var(--cl-text-sm);
  color: var(--cl-muted);
  margin: var(--cl-space-2) 0 0 0;
}

/* ── Produit & preview ──────────────────────────────────────────────────── */
.cutterlab-style-btns [data-testid="stHorizontalBlock"] {
  gap: 0.65rem !important;
}
.cutterlab-product-card {
  padding: var(--cl-card-padding) var(--cl-space-5);
  margin: var(--cl-space-2) 0 var(--cl-space-3) 0;
}
.cutterlab-product-card h4 {
  margin: 0 0 var(--cl-space-3) 0;
}
.cutterlab-product-meta {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--cl-space-3) var(--cl-space-5);
}
.cutterlab-product-meta .meta-item {
  color: var(--cl-muted);
}
.cutterlab-product-meta .meta-item strong {
  display: block;
  color: var(--cl-text);
  font-size: var(--cl-text-lg);
  font-weight: 700;
  margin-top: var(--cl-space-1);
}
.cutterlab-preview-frame {
  border-radius: var(--cl-radius-md);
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
  border-radius: var(--cl-radius-md);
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
  min-height: 280px !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stColumn"]:has(.cutterlab-crop-focus) [data-testid="stCustomComponentV1"] {
  min-height: 280px !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  [data-testid="stColumn"]:has(.cutterlab-crop-focus) [data-testid="stCustomComponentV1"] iframe {
  min-height: 280px !important;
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
  border-radius: var(--cl-radius-md) !important;
  padding: 0.75rem 0.85rem 0.95rem !important;
  box-sizing: border-box !important;
  box-shadow: var(--cl-shadow-card) !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stCaptionContainer"],
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stCaptionContainer"] {
  margin: 0 0 0.4rem 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.cl-correction-pane--photo) [data-testid="stCaptionContainer"] p,
[data-testid="stColumn"]:has(.cl-correction-pane--shape) [data-testid="stCaptionContainer"] p {
  font-size: var(--cl-text-sm) !important;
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
  font-size: var(--cl-text-sm);
  color: var(--cl-muted);
  line-height: var(--cl-line-height-body);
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
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-mobile-pane) {
  background: var(--cl-surface) !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius-md) !important;
  padding: 0.75rem 0.85rem 0.95rem !important;
  margin: 0 0 0.75rem 0 !important;
  overflow: hidden !important;
  box-sizing: border-box !important;
  box-shadow: var(--cl-shadow-card) !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-layout)
  > [data-testid="stVerticalBlock"] {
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

/* Lissage — pleine largeur dans le tiroir « Ajuster le dessin » */
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]) {
  width: 100% !important;
  align-items: flex-end !important;
  gap: var(--cl-space-2) !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])
  > [data-testid="stColumn"]:first-child {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])
  > [data-testid="stColumn"]:last-child {
  flex: 0 0 var(--cl-btn-reset-size) !important;
  width: var(--cl-btn-reset-size) !important;
  min-width: var(--cl-btn-reset-size) !important;
  max-width: var(--cl-btn-reset-size) !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-end !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stSlider"],
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stSlider"] > div,
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-baseweb="slider"] {
  width: 100% !important;
  max-width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage) [data-testid="stWidgetLabel"] label {
  font-size: var(--cl-text-sm) !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
  line-height: 1.3 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-correction-lissage)
  [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin-top: 0 !important;
}
[data-testid="stElementContainer"]:has(.cutterlab-correction-lissage) {
  height: 0 !important;
  overflow: hidden !important;
  margin: 0 !important;
  padding: 0 !important;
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
  border-radius: var(--cl-radius-md);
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

/* ── Alertes Streamlit (st.error / st.success / st.warning / st.info) ─── */
[data-testid="stAlert"],
[data-testid="stNotification"],
[data-testid="stSuccess"],
[data-testid="stException"],
[data-testid="stWarning"],
[data-testid="stInfo"] {
  border-radius: var(--cl-notice-radius) !important;
  border: none !important;
  background: transparent !important;
  padding: 0 !important;
  margin: var(--cl-space-2) 0 !important;
  font-size: var(--cl-text-sm) !important;
  line-height: var(--cl-line-height-tight) !important;
}
[data-testid="stAlert"] > div,
[data-testid="stNotification"] > div,
[data-testid="stSuccess"] > div,
[data-testid="stException"] > div,
[data-testid="stWarning"] > div,
[data-testid="stInfo"] > div,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"],
[data-testid="stNotification"] [data-testid="stMarkdownContainer"],
[data-testid="stSuccess"] [data-testid="stMarkdownContainer"],
[data-testid="stException"] [data-testid="stMarkdownContainer"],
[data-testid="stWarning"] [data-testid="stMarkdownContainer"],
[data-testid="stInfo"] [data-testid="stMarkdownContainer"] {
  border-radius: var(--cl-notice-radius) !important;
  border: 1px solid var(--cl-alert-info-border) !important;
  background: var(--cl-alert-info-bg) !important;
  padding: var(--cl-notice-padding-compact) var(--cl-space-3) !important;
  color: var(--cl-alert-info-text) !important;
  font-size: var(--cl-text-sm) !important;
  line-height: var(--cl-line-height-tight) !important;
  box-shadow: none !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] div,
[data-testid="stNotification"] p,
[data-testid="stNotification"] div,
[data-testid="stSuccess"] p,
[data-testid="stSuccess"] div,
[data-testid="stException"] p,
[data-testid="stException"] div,
[data-testid="stWarning"] p,
[data-testid="stWarning"] div,
[data-testid="stInfo"] p,
[data-testid="stInfo"] div {
  color: inherit !important;
  font-size: inherit !important;
}
[data-testid="stAlert"]:has([data-testid="stIconMaterial"]) > div,
[data-testid="stNotification"]:has([data-testid="stIconMaterial"]) > div,
[data-testid="stSuccess"] > div,
[data-testid="stException"] > div,
[data-testid="stWarning"] > div {
  display: flex !important;
  align-items: flex-start !important;
  gap: var(--cl-space-2) !important;
}
/* Succès */
[data-testid="stAlert"]:has([data-testid="stIconMaterial"][aria-label*="check"]),
[data-testid="stAlert"]:has([data-testid="stIconMaterial"][aria-label*="Check"]),
[data-testid="stNotification"]:has([data-testid="stIconMaterial"][aria-label*="check"]) > div,
[data-testid="stNotification"]:has([data-testid="stIconMaterial"][aria-label*="Check"]) > div,
div[data-testid="stAlert"][kind="success"] > div,
[data-testid="stAlert"][data-baseweb="notification"][kind="positive"] > div,
[data-testid="stSuccess"] > div {
  background: var(--cl-alert-success-bg) !important;
  border-color: var(--cl-alert-success-border) !important;
  color: var(--cl-alert-success-text) !important;
}
/* Erreur */
[data-testid="stAlert"]:has([data-testid="stIconMaterial"][aria-label*="error"]),
[data-testid="stAlert"]:has([data-testid="stIconMaterial"][aria-label*="Error"]),
[data-testid="stAlert"]:has([data-testid="stIconMaterial"][aria-label*="close"]),
[data-testid="stNotification"]:has([data-testid="stIconMaterial"][aria-label*="error"]) > div,
div[data-testid="stAlert"][kind="error"] > div,
[data-testid="stAlert"][data-baseweb="notification"][kind="negative"] > div,
[data-testid="stException"] > div {
  background: var(--cl-alert-error-bg) !important;
  border-color: var(--cl-alert-error-border) !important;
  color: var(--cl-alert-error-text) !important;
}
/* Avertissement */
[data-testid="stAlert"]:has([data-testid="stIconMaterial"][aria-label*="warning"]),
[data-testid="stAlert"]:has([data-testid="stIconMaterial"][aria-label*="Warning"]),
[data-testid="stNotification"]:has([data-testid="stIconMaterial"][aria-label*="warning"]) > div,
div[data-testid="stAlert"][kind="warning"] > div,
[data-testid="stAlert"][data-baseweb="notification"][kind="warning"] > div,
[data-testid="stWarning"] > div {
  background: var(--cl-alert-warning-bg) !important;
  border-color: var(--cl-alert-warning-border) !important;
  color: var(--cl-alert-warning-text) !important;
}

/* Feedback flottant — désactivé (déplacé dans le footer) */
.cutterlab-feedback-fab {
  display: none !important;
}

/* ── Mobile ─────────────────────────────────────────────────────────────── */
@media (max-width: 768px) {
  :root { --cl-page-gutter: 1rem; }
  [data-testid="stVerticalBlock"]:not(:has(.cl-topnav)) .stButton > button,
  [data-testid="stVerticalBlock"]:not(:has(.cl-topnav)) .stDownloadButton > button,
  [data-testid="stVerticalBlock"]:not(:has(.cl-topnav)) .stLinkButton > a {
    width: 100% !important;
    min-height: var(--cl-btn-h) !important;
  }
  [data-testid="stHorizontalBlock"]:has(.cutterlab-param-row)
    [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] > button {
    width: var(--cl-btn-reset-size) !important;
    min-width: var(--cl-btn-reset-size) !important;
    max-width: var(--cl-btn-reset-size) !important;
  }
}
@media (max-width: 959px) {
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
    """Design system Cutterlab — surfaces calmes, grilles produit, navigation minimaliste."""
    return """
/* ── Layout global ─────────────────────────────────────────────────────── */
.stApp {
  overflow-x: clip !important;
  min-height: var(--cl-shell-min-height) !important;
  display: flex !important;
  flex-direction: column !important;
}
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > section,
[data-testid="stAppViewContainer"] > section > div {
  min-height: var(--cl-shell-min-height) !important;
  display: flex !important;
  flex-direction: column !important;
  flex: 1 1 auto !important;
  transform: none !important;
  filter: none !important;
}
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
  position: relative !important;
  z-index: var(--cl-z-content) !important;
  min-height: var(--cl-shell-min-height) !important;
  display: flex !important;
  flex-direction: column !important;
  flex: 1 1 auto !important;
}
.block-container {
  max-width: var(--cl-page-max) !important;
  margin-left: auto !important;
  margin-right: auto !important;
  padding-top: 0 !important;
  padding-bottom: 0 !important;
  padding-left: var(--cl-page-gutter) !important;
  padding-right: var(--cl-page-gutter) !important;
  position: relative !important;
  z-index: var(--cl-z-content) !important;
  flex: 1 1 auto !important;
  display: flex !important;
  flex-direction: column !important;
  min-height: var(--cl-shell-min-height) !important;
  width: 100% !important;
  box-sizing: border-box !important;
}
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
  position: relative !important;
  z-index: var(--cl-z-content) !important;
}
/* Clearance footer — marqueur shell = espace réservé (pas de padding sous footer) */
[data-testid="stElementContainer"]:has(.cl-page-shell),
.cl-page-shell {
  display: block !important;
  flex: 0 0 auto !important;
  width: 100% !important;
  height: var(--cl-page-clearance) !important;
  min-height: var(--cl-page-clearance) !important;
  max-height: var(--cl-page-clearance) !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
  visibility: hidden !important;
  pointer-events: none !important;
  box-sizing: border-box !important;
}
.block-container:has(.cl-page-shell--with-dock)
  [data-testid="stElementContainer"]:has(.cl-page-shell),
.block-container:has(.cl-page-shell--with-dock) .cl-page-shell {
  height: var(--cl-page-clearance-dock) !important;
  min-height: var(--cl-page-clearance-dock) !important;
  max-height: var(--cl-page-clearance-dock) !important;
}
.block-container:has(.cl-page-shell--with-adjust):not(:has(.cl-page-shell--with-dock))
  [data-testid="stElementContainer"]:has(.cl-page-shell),
.block-container:has(.cl-page-shell--with-adjust):not(:has(.cl-page-shell--with-dock))
  .cl-page-shell {
  height: var(--cl-page-clearance-adjust) !important;
  min-height: var(--cl-page-clearance-adjust) !important;
  max-height: var(--cl-page-clearance-adjust) !important;
}
@media (max-width: 768px) {
  .block-container:has(.cl-page-shell--with-adjust):not(:has(.cl-page-shell--with-dock))
    [data-testid="stElementContainer"]:has(.cl-page-shell),
  .block-container:has(.cl-page-shell--with-adjust):not(:has(.cl-page-shell--with-dock))
    .cl-page-shell {
    height: var(--cl-page-clearance-adjust-mobile) !important;
    min-height: var(--cl-page-clearance-adjust-mobile) !important;
    max-height: var(--cl-page-clearance-adjust-mobile) !important;
  }
}
/* gap vertical — défini une seule fois dans theme_css() via --cl-space-2 */

/* ── Topbar — bandeau header + étapes (enfants directs block-container) ─── */
:root {
  --cl-topbar-pad-y: 0.875rem;
  --cl-topbar-step-gap: 0.75rem;
  --cl-topbar-content-gap: 1rem;
}
.cl-topbar-zone,
.cl-topbar-end {
  display: none !important;
  height: 0 !important;
  width: 0 !important;
  overflow: hidden !important;
  position: absolute !important;
}
.cl-stepbar-marker {
  display: none !important;
  height: 0 !important;
  width: 0 !important;
  overflow: hidden !important;
  position: absolute !important;
}
.block-container > [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-topbar-zone),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone) {
  gap: 0 !important;
  padding-top: 0 !important;
  margin-top: 0 !important;
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stElementContainer"]:has(.cl-topbar-zone),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stElementContainer"]:has(.cl-topbar),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stElementContainer"]:has(.cl-topbar-end) {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker) {
  position: sticky !important;
  top: 0 !important;
  z-index: var(--cl-z-topnav) !important;
  display: flex !important;
  align-items: center !important;
  justify-content: space-between !important;
  flex-wrap: nowrap !important;
  gap: 0.75rem !important;
  width: calc(100% + 2 * var(--cl-page-gutter)) !important;
  max-width: none !important;
  margin: 0 calc(-1 * var(--cl-page-gutter)) 0 !important;
  padding: var(--cl-topbar-pad-y) var(--cl-page-gutter) !important;
  box-sizing: border-box !important;
  background: var(--cl-bg-veil) !important;
  backdrop-filter: blur(12px);
  border-bottom: none !important;
  min-height: var(--cl-header-row-h) !important;
  --cl-header-logo-size: clamp(1.5rem, 2.75vw, 2.125rem);
  --cl-header-row-h: 2.5rem;
  --cl-header-logo-h: var(--cl-header-logo-size);
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone):not(:has(> [data-testid="stElementContainer"] .cl-stepbar-marker))
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone):not(:has(> [data-testid="stElementContainer"] .cl-stepbar-marker))
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker) {
  border-bottom: 1px solid var(--cl-border) !important;
  margin-bottom: var(--cl-topbar-content-gap) !important;
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stElementContainer"]:has(.cl-stepbar-marker),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stElementContainer"]:has(.cl-stepbar) {
  margin: 0 calc(-1 * var(--cl-page-gutter)) var(--cl-topbar-content-gap) !important;
  padding: var(--cl-topbar-step-gap) var(--cl-page-gutter) var(--cl-topbar-pad-y) !important;
  width: calc(100% + 2 * var(--cl-page-gutter)) !important;
  max-width: none !important;
  box-sizing: border-box !important;
  background: var(--cl-bg-veil) !important;
  backdrop-filter: blur(12px);
  border-top: 1px solid color-mix(in srgb, var(--cl-border) 72%, transparent) !important;
  border-bottom: 1px solid var(--cl-border) !important;
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stElementContainer"]:has(.cl-stepbar-marker) [data-testid="stMarkdownContainer"],
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stElementContainer"]:has(.cl-stepbar) [data-testid="stMarkdownContainer"] {
  margin: 0 !important;
  padding: 0 !important;
}

/* ── Header (colonnes logo / nav dans la topbar) ───────────────────────── */
.cl-header-brand {
  display: inline-flex;
  align-items: center;
  flex-wrap: nowrap;
  gap: 0.625rem;
  min-width: 0;
  line-height: 1;
  pointer-events: none;
}
.cl-header-meta {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}
.cl-header-sep,
.sa-topnav-tool-sep {
  font-size: 1.125rem;
  font-weight: 400;
  color: var(--cl-muted);
  opacity: 0.55;
  line-height: 1;
  flex: 0 0 auto;
}
.cl-header-category,
.sa-topnav-tool-title {
  font-size: var(--cl-text-lg);
  font-weight: 600;
  letter-spacing: -0.015em;
  color: var(--cl-muted);
  line-height: 1.15;
  white-space: nowrap;
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"],
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"] {
  display: flex !important;
  flex-direction: column !important;
  justify-content: center !important;
  align-self: center !important;
  min-height: var(--cl-header-row-h) !important;
  padding-top: 0 !important;
  padding-bottom: 0 !important;
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"]:has(.cl-header-brand-marker),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"]:has(.cl-brand-wrap),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"]:has(.cl-brand-wrap) {
  flex: 1 1 auto !important;
  min-width: 0 !important;
  width: auto !important;
  max-width: none !important;
  align-items: flex-start !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-header-brand-marker) [data-testid="stMarkdownContainer"] p,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] p {
  width: auto !important;
  max-width: none !important;
  overflow: visible !important;
}
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"]:has(.cl-header-nav-marker),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"]:has(.sa-nav-actions),
.block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
  > [data-testid="stColumn"]:has(.sa-nav-actions) {
  flex: 0 0 auto !important;
  width: auto !important;
  align-items: flex-end !important;
  justify-content: center !important;
  margin-left: auto !important;
}
[data-testid="stColumn"]:has(.cl-header-nav-marker),
[data-testid="stColumn"]:has(.sa-nav-actions) {
  align-items: flex-end !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.cl-header-nav-marker) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.cl-header-nav-marker)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.sa-nav-actions) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.sa-nav-actions)
  > [data-testid="stLayoutWrapper"]
  > [data-testid="stVerticalBlock"] {
  width: 100% !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: flex-end !important;
  justify-content: center !important;
  min-height: var(--cl-header-row-h) !important;
}
[data-testid="stColumn"]:has(.cl-header-nav-marker) [data-testid="stHorizontalBlock"],
[data-testid="stColumn"]:has(.sa-nav-actions) [data-testid="stHorizontalBlock"] {
  display: flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  justify-content: flex-end !important;
  align-items: center !important;
  gap: 1.25rem !important;
  width: auto !important;
  max-width: 100% !important;
  margin: 0 !important;
  min-height: var(--cl-header-row-h) !important;
}
[data-testid="stColumn"]:has(.cl-header-nav-marker)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"],
[data-testid="stColumn"]:has(.sa-nav-actions)
  [data-testid="stHorizontalBlock"]
  > [data-testid="stColumn"] {
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: max-content !important;
  max-width: none !important;
  align-items: center !important;
  justify-content: center !important;
  align-self: center !important;
}
[data-testid="stElementContainer"]:has(.cl-header-nav-marker),
[data-testid="stElementContainer"]:has(.sa-nav-actions) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker),
[data-testid="stColumn"]:has(.cl-brand-wrap) {
  position: relative !important;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.cl-brand-wrap) > [data-testid="stVerticalBlock"] {
  display: flex !important;
  align-items: center !important;
  min-height: var(--cl-header-row-h) !important;
  width: auto !important;
}

/* Menu navigation — liens texte, alignés sur une seule ligne */
[data-testid="stColumn"]:has(.sa-nav-item-wrap) {
  display: flex !important;
  flex-direction: column !important;
  align-items: center !important;
  justify-content: center !important;
  flex: 0 0 auto !important;
  width: auto !important;
  min-width: max-content !important;
  max-width: none !important;
  align-self: center !important;
}
[data-testid="stElementContainer"]:has(.sa-nav-item-wrap) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
.sa-nav-item-wrap {
  display: none !important;
  height: 0 !important;
  width: 0 !important;
  overflow: hidden !important;
}
.sa-nav-item {
  font-size: var(--cl-header-nav-size);
  font-weight: 500;
  color: var(--cl-muted);
  line-height: 1.2;
  white-space: nowrap;
}
.sa-nav-item.is-active {
  color: var(--cl-text);
  font-weight: 600;
}
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .sa-nav-item.is-active {
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
  height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
  min-height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
  padding: 0 !important;
  margin: 0 !important;
  line-height: 1.2 !important;
  font-size: var(--cl-header-nav-size) !important;
  white-space: nowrap;
}
[data-testid="stColumn"]:has(.sa-nav-item-wrap) [data-testid="stElementContainer"]:has(.sa-nav-item),
[data-testid="stColumn"]:has(.sa-nav-item-wrap) [data-testid="stElementContainer"]:has(.stButton) {
  margin: 0 !important;
  width: auto !important;
  max-width: 100% !important;
  display: flex !important;
  align-items: center !important;
  height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
}
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton {
  width: auto !important;
  min-width: 0 !important;
  flex-shrink: 0 !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
  min-height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-item-wrap) [data-testid="baseButton-tertiary"] {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  color: var(--cl-muted) !important;
  font-size: var(--cl-header-nav-size) !important;
  font-weight: 500 !important;
  line-height: 1.2 !important;
  min-height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
  height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
  padding: 0 !important;
  margin: 0 !important;
  white-space: nowrap !important;
  display: inline-flex !important;
  align-items: center !important;
  justify-content: center !important;
}
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton > button:hover,
[data-testid="stColumn"]:has(.sa-nav-item-wrap) [data-testid="baseButton-tertiary"]:hover {
  background: transparent !important;
  border: none !important;
  color: var(--cl-text) !important;
}
.cl-brand-wrap {
  display: none !important;
  height: 0 !important;
  width: 0 !important;
  overflow: hidden !important;
  position: absolute !important;
}
.sa-logo,
.cl-header-logo {
  font-size: var(--cl-header-logo-size, var(--cl-header-logo-h));
  font-weight: 900;
  letter-spacing: -0.045em;
  color: var(--cl-text);
  margin: 0;
  padding: 0;
  line-height: 1;
  display: inline-block;
  height: auto;
  text-align: left;
  white-space: nowrap;
  pointer-events: none;
  user-select: none;
  flex: 0 0 auto;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker):hover .sa-logo,
[data-testid="stColumn"]:has(.cl-header-brand-marker):hover .cl-header-logo,
[data-testid="stColumn"]:has(.cl-brand-wrap):hover .sa-logo {
  opacity: 0.72;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker),
[data-testid="stColumn"]:has(.cl-brand-wrap) {
  position: relative !important;
  flex: 1 1 auto !important;
  width: auto !important;
  min-width: 0 !important;
  max-width: none !important;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker) > [data-testid="stVerticalBlock"],
[data-testid="stColumn"]:has(.cl-brand-wrap) > [data-testid="stVerticalBlock"] {
  position: relative !important;
  width: auto !important;
  display: flex !important;
  align-items: center !important;
  min-height: var(--cl-header-row-h, var(--cl-header-logo-h)) !important;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-header-brand-marker) [data-testid="stMarkdownContainer"] p,
[data-testid="stColumn"]:has(.cl-header-brand-marker) [data-testid="stMarkdownContainer"] div,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] p,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stMarkdownContainer"] div {
  width: auto !important;
  max-width: none !important;
  overflow: visible !important;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker) [data-testid="stElementContainer"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stElementContainer"] {
  margin: 0 !important;
  width: auto !important;
}
[data-testid="stColumn"]:has(.cl-header-brand-marker)
  [data-testid="stElementContainer"]:has([data-testid="stButton"]),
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

/* ── Page Créer & grilles produit ──────────────────────────────────────── */
.sa-mvp-banner {
  margin: 0 0 0.625rem;
  max-width: min(100%, 40rem);
}
.sa-mvp-steps,
.cl-stepbar {
  margin: 0;
  max-width: 100%;
  width: 100%;
}
.sa-mvp-steps-list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--cl-space-2) var(--cl-space-3);
  list-style: none;
  margin: 0;
  padding: 0;
}
.sa-mvp-step {
  display: flex;
  align-items: center;
  gap: var(--cl-space-2);
  font-size: var(--cl-text-sm);
  line-height: var(--cl-line-height-tight);
  color: var(--cl-muted);
  min-width: 0;
}
.sa-mvp-step-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 1.35rem;
  height: 1.35rem;
  margin-top: 0;
  border-radius: 50%;
  font-size: var(--cl-text-xs);
  font-weight: 600;
  border: 1px solid var(--cl-border);
  background: var(--cl-surface);
  flex-shrink: 0;
}
.sa-mvp-step-label {
  max-width: 11rem;
  min-width: 0;
}
.sa-mvp-step.is-active {
  color: var(--cl-text);
  font-weight: 600;
}
.sa-mvp-step.is-active .sa-mvp-step-num {
  background: var(--cl-accent-soft);
  border-color: var(--cl-accent);
  color: var(--cl-text);
}
.sa-mvp-step.is-done .sa-mvp-step-num {
  background: var(--cl-accent-soft);
  border-color: var(--cl-border);
}
.sa-mvp-steps--vertical .sa-mvp-steps-list {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.3rem;
}
/* Desktop — 5 étapes sur une seule ligne */
@media (min-width: 641px) {
  .sa-mvp-steps:not(.sa-mvp-steps--vertical) .sa-mvp-steps-list {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    align-items: center;
    gap: var(--cl-space-2) var(--cl-space-1);
  }
  .sa-mvp-step-label {
    max-width: none;
  }
}
@media (min-width: 641px) and (max-width: 960px) {
  .sa-mvp-steps:not(.sa-mvp-steps--vertical) .sa-mvp-step {
    font-size: var(--cl-text-xs);
    gap: var(--cl-space-1);
  }
  .sa-mvp-steps:not(.sa-mvp-steps--vertical) .sa-mvp-steps-list {
    gap: var(--cl-space-1) 0.35rem;
  }
}
@media (max-width: 640px) {
  .sa-mvp-steps:not(.sa-mvp-steps--vertical) .sa-mvp-steps-list {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.3rem;
  }
  .sa-mvp-step-label {
    max-width: none;
  }
}
.sa-page-head {
  margin: 0.75rem 0 var(--cl-space-4);
  max-width: 44rem;
}
.sa-page-head h1 {
  font-size: clamp(1.75rem, 4vw + 0.5rem, 2.25rem) !important;
  font-weight: 800 !important;
  letter-spacing: -0.03em !important;
  line-height: var(--cl-line-height-heading) !important;
  margin: 0 0 var(--cl-space-3) 0 !important;
  padding: 0 !important;
}
.sa-lead {
  font-size: var(--cl-text-lg);
  line-height: var(--cl-line-height-body);
  color: var(--cl-muted);
  margin: 0;
}
.sa-lead-tail {
  white-space: nowrap;
}
.sa-create-how-it-works {
  margin: 0 0 var(--cl-section-gap);
  max-width: 44rem;
  background: color-mix(in srgb, var(--cl-surface) 92%, var(--cl-muted) 8%);
  overflow: hidden;
}
.sa-create-how-it-works-title {
  font-size: var(--cl-text-md);
  font-weight: 600;
  color: var(--cl-text);
  margin: 0 0 var(--cl-space-2);
  line-height: var(--cl-line-height-tight);
}
.sa-create-how-it-works-steps {
  margin: 0;
  padding-left: 1.2rem;
  font-size: var(--cl-text-sm);
  line-height: var(--cl-line-height-body);
  color: var(--cl-muted);
}
.sa-create-how-it-works-steps li {
  margin: 0.15rem 0;
  padding-left: 0.1rem;
}
.sa-create-how-it-works-steps li::marker {
  color: var(--cl-muted);
  font-weight: 500;
}
.sa-create-tools-available-label {
  margin: 0 0 var(--cl-space-3);
  font-size: var(--cl-text-md);
  font-weight: 600;
  color: var(--cl-text);
  line-height: var(--cl-line-height-tight);
}
.sa-shop-category {
  margin: 1.75rem 0 0;
}
.sa-shop-category-title {
  font-size: var(--cl-text-xl);
  font-weight: 700;
  margin: 0 0 var(--cl-space-2);
  color: var(--cl-text);
  line-height: var(--cl-line-height-tight);
}
.sa-shop-category-lead {
  font-size: var(--cl-text-md);
  color: var(--cl-muted);
  margin: 0 0 var(--cl-space-3);
  line-height: var(--cl-line-height-body);
}
.sa-shop-page-head {
  margin-bottom: 0.35rem;
}
[data-testid="stVerticalBlock"]:has(.sa-shop-page)
  [data-testid="stHorizontalBlock"] {
  align-items: stretch !important;
}
[data-testid="stVerticalBlock"]:has(.sa-shop-grid)
  > [data-testid="stHorizontalBlock"] {
  margin-bottom: 0.35rem !important;
}

/* Cartes plateforme — boutons visibles sous la carte (Créer / Boutique / Exemples) */
[data-testid="stColumn"]:has(.sa-platform-card-slot) > [data-testid="stVerticalBlock"] {
  gap: 0.55rem !important;
  min-height: 0 !important;
}
[data-testid="stColumn"]:has(.sa-platform-card-slot) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
  height: var(--cl-platform-card-body-h) !important;
  min-height: var(--cl-platform-card-body-h) !important;
  max-height: var(--cl-platform-card-body-h) !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-platform-card-slot)
  [data-testid="stElementContainer"]:has(.sa-product-card-slot)
  + [data-testid="stElementContainer"]:has(.stButton),
[data-testid="stColumn"]:has(.sa-platform-card-slot)
  [data-testid="stElementContainer"]:has(.sa-product-card-slot)
  + [data-testid="stElementContainer"]:has(.stLinkButton) {
  position: static !important;
  width: 100% !important;
  height: auto !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  z-index: auto !important;
}
[data-testid="stColumn"]:has(.sa-platform-card-slot)
  [data-testid="stElementContainer"]:has(.sa-product-card-slot)
  + [data-testid="stElementContainer"]:has(.stButton) .stButton > button,
[data-testid="stColumn"]:has(.sa-platform-card-slot)
  [data-testid="stElementContainer"]:has(.sa-product-card-slot)
  + [data-testid="stElementContainer"]:has(.stLinkButton) .stLinkButton > a {
  width: 100% !important;
  min-height: var(--cl-btn-h) !important;
  border-radius: var(--cl-btn-radius) !important;
  font-size: var(--cl-btn-font-size) !important;
}
[data-testid="stVerticalBlock"]:has(.sa-create-tools-available) .sa-platform-card,
[data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) .sa-platform-card,
[data-testid="stVerticalBlock"]:has(.sa-shop-grid) .sa-platform-card,
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-platform-card {
  pointer-events: auto !important;
  cursor: default !important;
}

/* Cartes exemples — bouton « Essayer » visible sous la carte */
[data-testid="stColumn"]:has(.sa-example-card) > [data-testid="stVerticalBlock"] {
  gap: var(--cl-space-2) !important;
  min-height: 0 !important;
}
[data-testid="stColumn"]:has(.sa-example-card)
  [data-testid="stElementContainer"]:has(.sa-example-card) {
  height: var(--cl-platform-card-body-h) !important;
  min-height: var(--cl-platform-card-body-h) !important;
  max-height: var(--cl-platform-card-body-h) !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-example-card)
  [data-testid="stElementContainer"]:has(.sa-example-card)
  + [data-testid="stElementContainer"]:has(.stButton) {
  position: static !important;
  width: 100% !important;
  height: auto !important;
  min-height: 0 !important;
  margin: var(--cl-space-1) 0 0 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-example-card)
  [data-testid="stElementContainer"]:has(.sa-example-card)
  + [data-testid="stElementContainer"]:has(.stButton) .stButton > button {
  width: 100% !important;
  min-height: var(--cl-btn-h) !important;
  border-radius: var(--cl-btn-radius) !important;
  font-size: var(--cl-btn-font-size) !important;
  font-weight: var(--cl-btn-font-weight) !important;
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  color: var(--cl-text) !important;
}
[data-testid="stColumn"]:has(.sa-example-card)
  [data-testid="stElementContainer"]:has(.sa-example-card)
  + [data-testid="stElementContainer"]:has(.stButton) .stButton > button:hover {
  background: var(--cl-surface-alt) !important;
  border-color: var(--cl-border-strong) !important;
}
.sa-product-card--action .sa-product-action-hint {
  display: none !important;
}

/* ── Grilles produit — colonnes égales, cartes HTML ─────────────────────── */
[data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-shop-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-shop-grid) > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] {
  gap: var(--cl-grid-gap) !important;
  align-items: stretch !important;
  width: 100% !important;
  flex-wrap: nowrap !important;
  margin-bottom: 0.875rem !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-shop-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-shop-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-product-card-slot) {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
  align-self: stretch !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-start !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-shop-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-shop-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
}
[data-testid="stVerticalBlock"]:has(.sa-create-tools-available) .sa-product-card,
[data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) .sa-product-card,
[data-testid="stVerticalBlock"]:has(.sa-shop-grid) .sa-product-card,
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-card,
[data-testid="stColumn"]:has(.sa-example-card) .sa-product-card {
  height: var(--cl-platform-card-body-h) !important;
  min-height: var(--cl-platform-card-body-h) !important;
  max-height: var(--cl-platform-card-body-h) !important;
  box-sizing: border-box !important;
  display: flex !important;
  flex-direction: column !important;
  overflow: hidden !important;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s !important;
  margin: 0 !important;
  pointer-events: none !important;
}
.sa-product-card {
  position: relative;
  overflow: hidden;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s;
}
.sa-product-visual {
  transition: background 0.15s;
}
[data-testid="stColumn"]:has(.cl-brand-wrap) .stButton button,
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="baseButton-tertiary"],
[data-testid="stColumn"]:has(.cl-brand-wrap) [data-testid="stBaseButton-tertiary"],
[data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton > button,
[data-testid="stColumn"]:has(.sa-nav-item-wrap) [data-testid="baseButton-tertiary"],
[data-testid="stVerticalBlock"]:has(.cl-topnav) .stButton > button,
[data-testid="stVerticalBlock"]:has(.cl-topnav) [data-testid="baseButton-tertiary"] {
  border: none !important;
  box-shadow: none !important;
  outline: none !important;
}
.sa-product-card--soon,
.sa-platform-card--soon {
  background: var(--cl-surface);
  border: var(--cl-card-border);
  border-style: solid;
  cursor: default;
  box-shadow: var(--cl-shadow-card);
  opacity: 1;
}
.sa-product-card--soon .sa-product-title,
.sa-platform-card--soon .sa-product-title {
  color: var(--cl-text);
}
.sa-product-card--soon .sa-product-desc,
.sa-platform-card--soon .sa-product-desc {
  color: var(--cl-muted);
}
.sa-product-soon-badge {
  position: absolute;
  top: var(--cl-space-2);
  right: var(--cl-space-2);
  z-index: 1;
  font-size: var(--cl-text-xs);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  padding: 0.15rem 0.4rem;
  border-radius: var(--cl-radius-sm);
  background: var(--cl-surface);
  border: 1px solid var(--cl-border-strong);
  color: var(--cl-muted);
  line-height: 1.2;
}
.sa-tool-soon-unavailable {
  margin: 0.35rem 0 0;
  padding: 0.55rem 0.65rem;
  text-align: center;
  font-size: var(--cl-text-sm);
  font-weight: 500;
  color: var(--cl-muted);
  line-height: 1.35;
  border: 1px dashed var(--cl-border-strong);
  border-radius: var(--cl-radius-sm);
  background: var(--cl-bg-soft);
}
.sa-create-tools-soon-head {
  margin: 2rem 0 0.85rem;
}
.sa-create-tools-soon-label {
  margin: 0;
  font-size: var(--cl-text-sm);
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--cl-muted);
}
.sa-product-visual {
  height: 4.25rem;
  background: var(--cl-visual-gradient);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.65rem;
}
.sa-product-visual--media {
  overflow: hidden;
  padding: 0;
  font-size: 0;
  background: var(--cl-visual-gradient);
  background-size: cover;
  background-position: center;
  background-repeat: no-repeat;
}
.sa-product-visual--media img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  padding: 0.65rem;
  box-sizing: border-box;
}
[data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-visual--media {
  height: 5.75rem;
}
.sa-product-title {
  margin: 0;
  padding: var(--cl-space-2) var(--cl-space-3) var(--cl-space-1);
}
.sa-product-desc {
  margin: 0;
  padding: 0 var(--cl-space-3) var(--cl-space-3);
}

@media (max-width: 768px) {
  .sa-lead-tail {
    white-space: normal;
  }
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-available) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:empty {
    display: none !important;
  }
  [data-testid="stVerticalBlock"]:has(.sa-create-tools-available) .sa-product-card,
  [data-testid="stVerticalBlock"]:has(.sa-create-tools-soon) .sa-product-card,
  [data-testid="stVerticalBlock"]:has(.sa-home-examples-grid) .sa-product-card {
    height: 10.5rem !important;
    min-height: 10.5rem !important;
    max-height: 10.5rem !important;
  }
  [data-testid="stColumn"]:has(.sa-platform-card-slot) [data-testid="stElementContainer"]:has(.sa-product-card-slot) {
    height: 10.5rem !important;
    min-height: 10.5rem !important;
    max-height: 10.5rem !important;
  }
}

/* Section exemples (accueil) */
.sa-home-examples {
  margin-top: var(--cl-space-8);
  padding-top: var(--cl-space-8);
  border-top: 1px solid var(--cl-border);
}
.sa-home-section-title {
  letter-spacing: -0.01em;
  margin: 0 0 var(--cl-space-2);
}
.sa-home-section-lead {
  line-height: var(--cl-line-height-body);
  color: var(--cl-muted);
  margin: 0 0 var(--cl-section-gap);
}

/* ── Mode création (header contexte outil) ─────────────────────────────── */
.sa-topnav-creation,
.cl-header-brand {
  display: inline-flex;
  align-items: center;
  flex-wrap: nowrap;
  gap: 0.625rem;
  min-width: 0;
  line-height: 1;
  pointer-events: none;
}
.sa-topnav-creation .sa-logo,
.cl-header-brand .cl-header-logo {
  flex: 0 0 auto;
  height: auto;
  line-height: 1;
}
[data-testid="stColumn"]:has(.sa-topnav-creation-marker):hover .sa-logo,
[data-testid="stColumn"]:has(.sa-topnav-creation-marker):hover .cl-header-logo {
  opacity: 0.72;
}
[data-testid="stColumn"]:has(.sa-topnav-creation-marker) .stButton > button {
  cursor: pointer !important;
}
@media (max-width: 768px) {
  .block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
    > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker),
  .block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
    > [data-testid="stLayoutWrapper"]
    > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker) {
    flex-wrap: wrap !important;
    gap: 0.5rem 0.75rem !important;
    padding-top: var(--cl-topbar-pad-y) !important;
    padding-bottom: var(--cl-topbar-pad-y) !important;
  }
  .block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
    > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
    > [data-testid="stColumn"]:has(.cl-brand-wrap),
  .block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
    > [data-testid="stLayoutWrapper"]
    > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
    > [data-testid="stColumn"]:has(.cl-brand-wrap) {
    flex: 1 1 auto !important;
    min-width: min(100%, 12rem) !important;
  }
  .block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
    > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
    > [data-testid="stColumn"]:has(.sa-nav-actions),
  .block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
    > [data-testid="stLayoutWrapper"]
    > [data-testid="stHorizontalBlock"]:has(.cl-header-brand-marker)
    > [data-testid="stColumn"]:has(.sa-nav-actions) {
    flex: 1 1 auto !important;
    margin-left: auto !important;
  }
  .block-container > [data-testid="stVerticalBlock"]:has(.cl-topbar-zone)
    > [data-testid="stElementContainer"]:has(.cl-stepbar-marker) {
    padding-top: var(--cl-topbar-step-gap) !important;
    padding-bottom: var(--cl-topbar-pad-y) !important;
    margin-bottom: var(--cl-topbar-content-gap) !important;
  }
  .cl-header-brand,
  .cl-brand-group,
  .sa-topnav-creation {
    flex-wrap: wrap;
    gap: 0.25rem 0.5rem;
  }
  .cl-header-category,
  .sa-topnav-tool-title,
  .cl-header-sep,
  .sa-topnav-tool-sep {
    white-space: normal;
  }
}

/* ── Parcours création — stack et cartes autonomes (Phase 11.3) ─────────── */
.cl-creation-stack,
.cl-creation-panel-actions {
  display: none !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-creation-stack) {
  display: flex !important;
  flex-direction: column !important;
  gap: var(--cl-space-2) !important;
  width: 100% !important;
  max-width: var(--cl-workspace-max) !important;
  margin: var(--cl-space-1) auto 0 !important;
  padding: 0 !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  box-sizing: border-box !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-creation-stack)
  > [data-testid="stElementContainer"]:has(.cl-creation-stack) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-creation-stack)
  > [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-creation-stack)
  > [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-drawer),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-creation-stack)
  > [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone) {
  margin: 0 !important;
}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage) {
  width: 100% !important;
  max-width: var(--cl-workspace-max) !important;
  padding: var(--cl-stage-padding) var(--cl-stage-padding) var(--cl-space-4) !important;
  margin: 0 0 0 0 !important;
  min-height: 45vh !important;
  display: flex !important;
  flex-direction: column !important;
  align-items: stretch !important;
  justify-content: center !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload)) {
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  border-radius: var(--cl-radius-lg) !important;
  box-shadow: var(--cl-shadow-card) !important;
  margin-bottom: var(--cl-space-3) !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload) {
  background: transparent !important;
  border: none !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  min-height: 40vh !important;
  padding: 2rem 0 2.5rem !important;
  align-items: center !important;
  justify-content: center !important;
}
/* Carte upload — st.container(border=True) = stVerticalBlock bordé (Streamlit récent) */
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload) {
  max-width: 28rem !important;
  width: calc(100% - 1rem) !important;
  margin: 0 auto !important;
  border: var(--cl-card-border) !important;
  border-radius: var(--cl-radius-lg) !important;
  background: var(--cl-surface) !important;
  box-shadow: var(--cl-shadow-card) !important;
  overflow: hidden !important;
  padding: 0 !important;
  gap: 0 !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload):has([data-testid="stFileUploader"]:hover),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload):has([data-testid="stFileUploader"]:focus-within) {
  border-color: var(--cl-accent) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stElementContainer"]:has(.sa-stage-upload):not(:has(.cl-stage-upload-head)) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
.sa-stage-upload {
  display: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stWidgetLabel"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stTooltipIcon"] {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
.cl-stage-upload-head {
  text-align: center;
  margin: 0;
  padding: var(--cl-space-6) var(--cl-space-6) var(--cl-space-5);
  background: var(--cl-visual-gradient);
  border-bottom: 1px solid var(--cl-border);
}
.cl-stage-upload-title {
  font-size: var(--cl-text-xl);
  font-weight: 700;
  margin: 0 0 var(--cl-space-2);
  letter-spacing: -0.01em;
  color: var(--cl-text);
}
.cl-stage-upload-lead {
  font-size: var(--cl-text-md);
  color: var(--cl-muted);
  line-height: var(--cl-line-height-body);
  margin: 0;
}
.cl-stage-upload-formats {
  display: inline-block;
  margin: var(--cl-space-3) 0 0;
  padding: var(--cl-space-1) var(--cl-space-2);
  font-size: var(--cl-text-xs);
  font-weight: 600;
  color: var(--cl-muted);
  letter-spacing: 0.02em;
  background: var(--cl-surface);
  border: 1px solid var(--cl-border);
  border-radius: var(--cl-radius-sm);
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stElementContainer"]:has([data-testid="stFileUploader"]) {
  padding: var(--cl-space-4) var(--cl-space-5) var(--cl-space-3) !important;
  margin: 0 !important;
  background: var(--cl-surface) !important;
}
.cl-stage-upload-foot {
  margin: 0;
  padding: var(--cl-space-3) var(--cl-space-5) var(--cl-space-4);
  border-top: 1px solid var(--cl-border);
  background: var(--cl-bg-soft);
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stElementContainer"]:has(.cl-stage-upload-foot) {
  padding: 0 !important;
  margin: 0 !important;
}
.cl-stage-upload-tips {
  margin: 0;
  font-size: var(--cl-text-sm);
  color: var(--cl-muted);
}
.cl-stage-upload-tips summary {
  cursor: pointer;
  font-weight: 600;
  color: var(--cl-text);
  list-style: none;
  user-select: none;
  padding: 0.1rem 0;
  font-size: var(--cl-text-sm);
}
.cl-stage-upload-tips summary::-webkit-details-marker {
  display: none;
}
.cl-stage-upload-tips summary::before {
  content: "▸ ";
  font-size: var(--cl-text-xs);
}
.cl-stage-upload-tips[open] summary::before {
  content: "▾ ";
}
.cl-stage-upload-tips .cutterlab-import-hint-list {
  margin: var(--cl-space-2) 0 0;
  padding-left: 1.1rem;
  line-height: var(--cl-line-height-body);
  font-size: var(--cl-text-sm);
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] {
  width: 100% !important;
  max-width: none !important;
  margin: 0 !important;
  border: 1.5px dashed var(--cl-border-strong) !important;
  border-radius: var(--cl-radius-sm) !important;
  padding: 1.25rem 1rem !important;
  background: var(--cl-bg-soft) !important;
  box-sizing: border-box !important;
  transition: border-color 0.15s ease, background 0.15s ease !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploaderDropzone"] {
  display: flex !important;
  flex-direction: column !important;
  align-items: stretch !important;
  justify-content: center !important;
  gap: 0.75rem !important;
  min-height: 5.5rem !important;
  border: none !important;
  background: transparent !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploaderDropzone"]::before {
  content: "Glissez un fichier ici ou choisissez-le ci-dessous";
  display: block;
  text-align: center;
  font-size: var(--cl-text-sm);
  font-weight: 600;
  color: var(--cl-text);
  line-height: 1.45;
  padding: 0 0.25rem;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] section {
  padding: 0 !important;
  align-items: stretch !important;
  width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] small,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] [data-testid="stFileUploaderDropzoneInstructions"] {
  display: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] [data-testid="stIconMaterial"] {
  display: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload):has([data-testid="stFileUploader"]:hover),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload):has([data-testid="stFileUploader"]:focus-within) {
  border-color: var(--cl-accent) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload):has([data-testid="stFileUploader"]:hover)
  [data-testid="stFileUploader"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload):has([data-testid="stFileUploader"]:focus-within)
  [data-testid="stFileUploader"] {
  border-color: var(--cl-accent) !important;
  background: var(--cl-accent-soft) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] button {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  width: 100% !important;
  min-height: var(--cl-btn-h) !important;
  margin: 0 !important;
  padding: 0 var(--cl-btn-padding-x) !important;
  font-weight: var(--cl-btn-font-weight) !important;
  font-size: 0 !important;
  font-family: var(--cl-font) !important;
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  border-radius: var(--cl-btn-radius) !important;
  color: var(--cl-text) !important;
  box-shadow: none !important;
  text-align: center !important;
  transition: var(--cl-btn-transition) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] button > div,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] button p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] button span {
  display: none !important;
  width: 0 !important;
  height: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] button::after {
  content: "Choisir un fichier";
  display: block;
  width: 100%;
  font-size: var(--cl-btn-font-size) !important;
  line-height: 1.3 !important;
  font-weight: var(--cl-btn-font-weight) !important;
  text-align: center !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] button:hover {
  background: var(--cl-bg-soft) !important;
  border-color: var(--cl-border-strong) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .sa-stage-upload)
  [data-testid="stFileUploader"] button:focus-visible {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 3px var(--cl-accent-soft) !important;
  outline: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stElementContainer"]:has(.cutterlab-stage-preview-controls),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt) {
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  > [data-testid="stHorizontalBlock"] {
  max-width: none !important;
  width: 100% !important;
  margin: 0.75rem 0 0 !important;
  gap: 0.75rem !important;
  align-items: center !important;
  align-self: stretch !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  [data-testid="stElementContainer"]:has([data-testid="stToggle"]) {
  width: 100% !important;
  max-width: none !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  [data-testid="stToggle"] {
  width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] label {
  font-size: var(--cl-text-sm) !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] .stButton button,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  [data-testid="stColumn"] .stButton button,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cutterlab-stage-preview-controls)
  [data-testid="stElementContainer"]:has(.stButton) .stButton button {
  width: 100% !important;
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
  font-size: var(--cl-text-xl);
  font-weight: 700;
  margin: 0 0 var(--cl-space-2);
  text-align: center;
  letter-spacing: -0.01em;
}
.cl-stage-empty-desc {
  font-size: var(--cl-text-sm);
  color: var(--cl-muted);
  line-height: var(--cl-line-height-body);
  margin: 0 auto;
  text-align: center;
  max-width: 22rem;
}
.cutterlab-stage-hint {
  text-align: center;
  color: var(--cl-muted);
  font-size: var(--cl-text-sm);
  font-weight: 500;
  margin: 0;
  line-height: var(--cl-line-height-tight);
}
.cl-stage-preview-ready {
  margin: 0 auto var(--cl-space-2);
}
@media (min-width: 769px) {
  .cl-stage-preview-ready.cl-notice--fit {
    white-space: nowrap;
  }
}
.cl-mvp-order-trust {
  max-width: min(100%, 26rem);
  margin: 0 0 var(--cl-space-2);
}
.cl-mvp-order-trust p {
  margin: 0;
}
.cl-projects-disabled-fallback,
.cl-projects-unavailable {
  max-width: min(100%, 28rem);
  margin: 0 auto var(--cl-space-3);
}
.cl-projects-unavailable p {
  margin: 0;
}
.cutterlab-stage-loading {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.85rem;
  padding: 2rem 1rem;
  min-height: 12rem;
}
.cutterlab-stage-loading-spinner {
  width: 1.75rem;
  height: 1.75rem;
  border: 2px solid var(--cl-border);
  border-top-color: var(--cl-accent);
  border-radius: 50%;
  animation: cutterlab-stage-spin 0.75s linear infinite;
}
@keyframes cutterlab-stage-spin {
  to { transform: rotate(360deg); }
}
@media (prefers-reduced-motion: reduce) {
  .cutterlab-stage-loading-spinner {
    animation: none;
    border-top-color: var(--cl-border);
    opacity: 0.65;
  }
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]) {
  width: 100% !important;
  max-width: none !important;
  align-self: stretch !important;
  margin-inline: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  [data-testid="stPlotlyChart"] {
  width: 100% !important;
  max-width: none !important;
  margin-inline: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  [data-testid="stPlotlyChart"] > div,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  [data-testid="stPlotlyChart"] .js-plotly-plot,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  [data-testid="stPlotlyChart"] .plot-container,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  [data-testid="stPlotlyChart"] .svg-container {
  width: 100% !important;
  max-width: none !important;
  margin-inline: 0 !important;
  background: transparent !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage)
  [data-testid="stPlotlyChart"] .js-plotly-plot {
  min-height: 40vh !important;
}

.cl-stage-shape-issue {
  max-width: min(100%, 24rem);
  margin: 0 auto;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  .cl-stage-shape-issue,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload))
  .cl-stage-empty-wrap {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  padding-left: 0 !important;
  padding-right: 0 !important;
}
.cl-stage-shape-issue--error {
  border-color: var(--cl-alert-error-border);
  background: var(--cl-alert-error-bg);
  color: var(--cl-alert-error-text);
}
.cl-stage-shape-issue-title {
  margin: 0 0 var(--cl-space-1);
  font-size: var(--cl-text-md);
  font-weight: 700;
  color: inherit;
  letter-spacing: -0.01em;
}
.cl-stage-shape-issue-lead {
  margin: 0;
  font-size: inherit;
  line-height: inherit;
  color: inherit;
  opacity: 0.92;
}
.cl-contour-validation-inner {
  display: none !important;
}
.cl-contour-validation-preview,
.cl-contour-validation-actions {
  display: none !important;
}
.cl-stage-contour-validation {
  width: 100%;
  max-width: min(100%, 26rem);
  margin: 0 auto;
  padding: 0;
  text-align: center;
}
.cl-stage-contour-validation-title {
  margin: 0 0 var(--cl-space-1);
  font-size: var(--cl-text-lg);
  font-weight: 700;
  color: var(--cl-text);
  letter-spacing: -0.01em;
  line-height: var(--cl-line-height-tight);
}
.cl-stage-contour-validation-lead {
  margin: 0 0 var(--cl-space-1);
  font-size: var(--cl-text-sm);
  line-height: var(--cl-line-height-tight);
  color: var(--cl-muted);
}
.cl-stage-contour-validation-help {
  margin: 0 0 var(--cl-space-2);
  font-size: var(--cl-text-xs);
  line-height: 1.35;
  color: var(--cl-muted);
}
@media (min-width: 769px) {
  .cl-stage-contour-validation-lead,
  .cl-stage-contour-validation-help {
    white-space: nowrap;
  }
}
@media (max-width: 768px) {
  .cl-stage-contour-validation-lead,
  .cl-stage-contour-validation-help {
    white-space: normal;
  }
}
/* Carte « Contour détecté » — colonne centrale unique */
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.cl-contour-validation-inner) {
  min-height: auto !important;
  padding-top: var(--cl-space-4) !important;
  padding-bottom: var(--cl-space-4) !important;
  justify-content: flex-start !important;
  align-items: center !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner) {
  width: min(35rem, 100%) !important;
  max-width: 35rem !important;
  margin-inline: auto !important;
  padding: 0 !important;
  gap: var(--cl-space-2) !important;
  align-items: center !important;
  display: flex !important;
  flex-direction: column !important;
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
  box-sizing: border-box !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner)
  > [data-testid="stElementContainer"] {
  width: 100% !important;
  max-width: 35rem !important;
  margin-inline: auto !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner)
  > [data-testid="stElementContainer"]:has(.cl-contour-validation-inner),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner)
  > [data-testid="stElementContainer"]:has(.cl-contour-validation-preview),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner)
  > [data-testid="stElementContainer"]:has(.cl-contour-validation-actions),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner)
  > [data-testid="stElementContainer"]:has(.cl-stage-contour-preview),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner)
  > [data-testid="stElementContainer"]:has(.cl-stage-contour-validation-actions),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner)
  > [data-testid="stElementContainer"]:has(.cutterlab-shape-preview) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-preview) {
  width: 100% !important;
  max-width: 20rem !important;
  margin-inline: auto !important;
  padding: 0 !important;
  align-items: center !important;
  display: flex !important;
  flex-direction: column !important;
  box-sizing: border-box !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-preview)
  [data-testid="stElementContainer"]:has([data-testid="stImage"]),
html body .stApp [data-testid="stVerticalBlock"]:has(.cl-contour-validation-inner)
  [data-testid="stElementContainer"]:has([data-testid="stImage"]) {
  display: flex !important;
  justify-content: center !important;
  align-items: center !important;
  width: 100% !important;
  margin: 0 auto !important;
  text-align: center !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cl-contour-validation-inner)
  [data-testid="stImage"],
html body .stApp [data-testid="stVerticalBlock"]:has(.cl-contour-validation-preview)
  [data-testid="stImage"] {
  margin: 0 auto !important;
  width: auto !important;
  max-width: min(18rem, 100%) !important;
  text-align: center !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.cl-contour-validation-inner)
  [data-testid="stImage"] img,
html body .stApp [data-testid="stVerticalBlock"]:has(.cl-contour-validation-preview)
  [data-testid="stImage"] img {
  display: block !important;
  margin: 0 auto !important;
  max-width: min(18rem, 100%) !important;
  width: auto !important;
  height: auto !important;
  border: 1px solid var(--cl-border);
  border-radius: var(--cl-radius-sm);
  background: #fff;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-actions) {
  width: 100% !important;
  max-width: 28rem !important;
  margin-inline: auto !important;
  padding: 0 !important;
  align-items: stretch !important;
  display: flex !important;
  flex-direction: column !important;
  box-sizing: border-box !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-actions)
  [data-testid="stHorizontalBlock"] {
  width: 100% !important;
  max-width: none !important;
  margin: 0 !important;
  gap: var(--cl-space-2) !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-actions)
  > [data-testid="stElementContainer"]:has(.stButton) {
  width: 100% !important;
  margin: 0 !important;
}
@media (max-width: 640px) {
  html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-inner) {
    max-width: min(35rem, 100%) !important;
  }
  html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-contour-validation-actions)
    > [data-testid="stElementContainer"]:has(.stButton)
    + [data-testid="stElementContainer"]:has(.stButton) {
    margin-top: var(--cl-space-2) !important;
  }
}
[data-testid="stVerticalBlock"]:has(.cutterlab-stage-adjust-cta)
  [data-testid="stElementContainer"]:has(.cutterlab-stage-adjust-cta) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-stage-adjust-cta)
  [data-testid="stElementContainer"]:has(.stButton) {
  width: 100% !important;
  max-width: 26rem !important;
  margin: 0.85rem auto 0 !important;
}
/* Tiroir « Ajuster le dessin » — entre scène et dock bas */
[data-testid="stElementContainer"]:has(.cutterlab-adjust-drawer),
[data-testid="stElementContainer"]:has(.cutterlab-adjust-footer),
[data-testid="stElementContainer"]:has(.cutterlab-adjust-body),
[data-testid="stElementContainer"]:has(.cl-correction-lissage-panel) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
.cutterlab-adjust-drawer,
.cutterlab-adjust-footer,
.cutterlab-adjust-actions,
.cutterlab-adjust-body,
.cl-correction-lissage-panel {
  display: none !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-drawer) {
  width: 100% !important;
  max-width: var(--cl-workspace-max) !important;
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  border-radius: var(--cl-radius-lg) !important;
  box-shadow: var(--cl-shadow-card) !important;
  padding: var(--cl-panel-padding) var(--cl-space-4) var(--cl-space-4) !important;
  margin: 0 0 var(--cl-space-3) 0 !important;
  height: auto !important;
  min-height: 0 !important;
  max-height: none !important;
  overflow: visible !important;
  box-sizing: border-box !important;
  display: block !important;
  align-self: stretch !important;
}
.cl-adjust-drawing-head {
  margin: 0 0 0.85rem 0;
  padding: 0 0 0.85rem 0;
  border-bottom: 1px solid var(--cl-border);
}
.cl-adjust-drawing-lead {
  margin: var(--cl-space-2) 0 0;
  font-size: var(--cl-text-sm);
  line-height: var(--cl-line-height-body);
  color: var(--cl-muted);
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-footer) {
  position: relative !important;
  z-index: 1 !important;
  background: var(--cl-bg-soft) !important;
  margin: var(--cl-space-4) 0 var(--cl-space-3) 0 !important;
  padding: var(--cl-space-4) 0 var(--cl-space-4) 0 !important;
  border-top: 1px solid var(--cl-border) !important;
  box-sizing: border-box !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-footer)
  [data-testid="stHorizontalBlock"] {
  gap: 0.75rem !important;
  margin: 0 !important;
  width: 100% !important;
  align-items: stretch !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-drawer)
  .cutterlab-section-heading {
  font-size: var(--cl-text-md);
  font-weight: 700;
  color: var(--cl-text);
  margin: 0;
  line-height: var(--cl-line-height-tight);
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-drawer)
  [data-testid="stColumn"]:has(.cl-correction-pane--photo),
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-drawer)
  [data-testid="stColumn"]:has(.cl-correction-pane--shape) {
  overflow: hidden !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-drawer)
  [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-mobile-pane) {
  margin-bottom: 0.75rem !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-adjust-drawer)
  [data-testid="stColumn"]:has(.stButton) .stButton button {
  min-height: var(--cl-btn-h) !important;
  height: auto !important;
  font-size: var(--cl-btn-font-size) !important;
  border-radius: var(--cl-btn-radius) !important;
  padding: 0 var(--cl-btn-padding-x) !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel) {
  margin: 0.85rem 0 0.25rem !important;
  padding: 0.75rem 0.85rem 0.85rem !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius-sm) !important;
  background: var(--cl-surface) !important;
  box-sizing: border-box !important;
  max-width: 34rem !important;
  overflow: hidden !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"]) {
  align-items: flex-end !important;
  gap: var(--cl-space-2) !important;
  width: 100% !important;
  max-width: 100% !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])
  > [data-testid="stColumn"]:first-child {
  flex: 1 1 0 !important;
  min-width: 0 !important;
  max-width: none !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel)
  [data-testid="stHorizontalBlock"]:has([data-testid="stSlider"])
  > [data-testid="stColumn"]:last-child {
  flex: 0 0 var(--cl-btn-reset-size) !important;
  width: var(--cl-btn-reset-size) !important;
  min-width: var(--cl-btn-reset-size) !important;
  max-width: var(--cl-btn-reset-size) !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-end !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel)
  [data-testid="stColumn"]:has(.cutterlab-param-reset) [data-testid="stButton"] {
  margin-top: 0 !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel)
  [data-testid="stWidgetLabel"] {
  margin-bottom: 0.25rem !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel)
  [data-testid="stTooltipIcon"],
html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel)
  [data-testid="stWidgetLabel"] [data-testid="stTooltipHoverTarget"] {
  vertical-align: middle !important;
}
@media (max-width: 768px) {
  [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):not(:has(.sa-stage-upload)) {
    padding: 1.15rem 0.85rem 1.35rem !important;
  }
  html body .stApp [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-correction-lissage-panel) {
    max-width: none !important;
  }
}

/* ── Dock bas / panneau final ───────────────────────────────────────────── */
.cutterlab-bottom-control-panel,
.cl-final-panel { display: none; }
.cl-final-panel-zone,
.cl-final-panel-end {
  display: none !important;
  height: 0 !important;
  width: 0 !important;
  overflow: hidden !important;
  position: absolute !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone) {
  position: sticky !important;
  bottom: var(--cl-footer-h) !important;
  z-index: var(--cl-z-dock) !important;
  width: 100% !important;
  max-width: var(--cl-workspace-max) !important;
  min-height: 0 !important;
  background: var(--cl-surface) !important;
  backdrop-filter: none;
  border: var(--cl-card-border) !important;
  border-radius: var(--cl-radius-lg) !important;
  box-shadow: var(--cl-shadow-card) !important;
  padding: 1rem !important;
  margin: 0 0 var(--cl-space-2) 0 !important;
  box-sizing: border-box !important;
  overflow: hidden !important;
  display: flex !important;
  flex-direction: column !important;
  gap: 0.875rem !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-panel-zone),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-panel),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cutterlab-bottom-control-panel),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-panel-end),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cutterlab-panel-row-inputs),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-creation-panel-actions) {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-settings-card) {
  margin: 0 !important;
  padding: 0.625rem 0.75rem 0 !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius-md) var(--cl-radius-md) 0 0 !important;
  background: var(--cl-bg-soft) !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-settings-card)
  ~ [data-testid="stElementContainer"]:not(:has(.cl-final-bottom-row)):not(:has(.cl-final-panel-end)) {
  margin: 0 !important;
  padding: 0 0.75rem !important;
  border-left: 1px solid var(--cl-border) !important;
  border-right: 1px solid var(--cl-border) !important;
  background: var(--cl-bg-soft) !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:not(:has(.cl-final-bottom-row)):has(+ [data-testid="stElementContainer"]:has(.cl-final-bottom-row)) {
  padding-bottom: 0.625rem !important;
  border-bottom: 1px solid var(--cl-border) !important;
  border-radius: 0 0 var(--cl-radius-md) var(--cl-radius-md) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-final-price-card),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stHorizontalBlock"] {
  margin: 0 !important;
  min-height: 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-final-price-card),
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
  + [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions)
  + [data-testid="stHorizontalBlock"] {
  display: grid !important;
  grid-template-columns: minmax(0, 1.5fr) minmax(min(100%, 23.75rem), 0.85fr) !important;
  align-items: stretch !important;
  gap: 0.625rem !important;
  width: 100% !important;
  margin: 0 !important;
  padding: 0.75rem 0 0 0 !important;
  border-top: 1px solid var(--cl-border) !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stHorizontalBlock"]:has(.cl-final-price-card)
  > [data-testid="stColumn"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  > [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
  width: 100% !important;
  min-width: 0 !important;
  max-width: none !important;
  flex: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-panel-section-title {
  margin: 0 0 0.5rem 0 !important;
  font-size: var(--cl-text-xs) !important;
  font-weight: 700 !important;
  letter-spacing: 0.04em !important;
  text-transform: uppercase !important;
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-hero-price {
  margin: 0 !important;
  width: 100% !important;
  min-height: 0 !important;
  align-items: center !important;
  flex-wrap: wrap;
  gap: var(--cl-space-1) var(--cl-space-2);
  padding: 0.625rem 0.75rem !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius-md) !important;
  background: var(--cl-bg-soft) !important;
  box-sizing: border-box;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-hero-price .price-disclaimer {
  flex-basis: 100%;
  margin-top: var(--cl-space-1);
  font-size: var(--cl-text-xs);
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-hero-price .price-value {
  font-size: var(--cl-text-xl);
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-hero-price .price-meta {
  font-size: var(--cl-text-sm);
  font-weight: 500;
  color: var(--cl-muted);
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
  display: flex !important;
  flex-direction: column !important;
  justify-content: center !important;
  align-items: stretch !important;
  gap: var(--cl-space-2) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions)
  + [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.cutterlab-panel-price) {
  align-items: center !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-adjust-prompt {
  display: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stElementContainer"]:has(.cutterlab-adjust-prompt)
  + [data-testid="stElementContainer"] .stButton > button {
  min-height: var(--cl-btn-h-compact) !important;
  font-size: var(--cl-text-sm) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stWidgetLabel"] label {
  font-size: var(--cl-text-xs) !important;
  color: var(--cl-muted) !important;
  font-weight: 600 !important;
  text-transform: none !important;
  letter-spacing: 0 !important;
  line-height: 1.35 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .stNumberInput input,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-baseweb="select"] > div,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group)
  .stNumberInput input,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group)
  [data-baseweb="select"] > div {
  min-height: var(--cl-input-h) !important;
  border-radius: var(--cl-radius-sm) !important;
  font-size: var(--cl-text-md) !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  box-shadow: none !important;
  transition: border-color 0.15s ease, box-shadow 0.15s ease, background 0.15s ease !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .stNumberInput input:focus,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-baseweb="select"]:focus-within > div,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group)
  .stNumberInput input:focus,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group)
  [data-baseweb="select"]:focus-within > div {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 3px var(--cl-accent-soft) !important;
  outline: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-baseweb="select"] svg,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group)
  [data-baseweb="select"] svg {
  color: var(--cl-muted) !important;
  fill: currentColor !important;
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
  gap: var(--cl-space-2) !important;
  width: 100% !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:first-child,
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:last-child {
  flex: 0 0 var(--cl-btn-reset-size) !important;
  width: var(--cl-btn-reset-size) !important;
  min-width: var(--cl-btn-reset-size) !important;
  max-width: var(--cl-btn-reset-size) !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-end !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] {
  margin-top: 0 !important;
  width: 100% !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] button {
  min-height: var(--cl-btn-reset-size) !important;
  height: var(--cl-btn-reset-size) !important;
  width: var(--cl-btn-reset-size) !important;
  min-width: var(--cl-btn-reset-size) !important;
  max-width: var(--cl-btn-reset-size) !important;
  padding: 0 !important;
  font-size: var(--cl-text-xl) !important;
  font-weight: var(--cl-btn-font-weight) !important;
  line-height: 1 !important;
  border-radius: var(--cl-btn-radius) !important;
  background: var(--cl-surface) !important;
  border: var(--cl-card-border) !important;
  color: var(--cl-text) !important;
  box-shadow: none !important;
  transition: var(--cl-btn-transition) !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:nth-child(2) {
  flex: 1 1 0 !important;
  min-width: 0 !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] button:hover {
  background: var(--cl-bg-soft) !important;
  border-color: var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
}
[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] button:focus-visible {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 3px var(--cl-accent-soft) !important;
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
    margin-top: 0 !important;
  }
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:has(.cutterlab-size-step))
    > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] > button {
    width: var(--cl-btn-reset-size) !important;
    min-width: var(--cl-btn-reset-size) !important;
    max-width: var(--cl-btn-reset-size) !important;
  }
}
.cutterlab-panel-settings-group {
  display: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group):not(:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)) {
  margin: 0 !important;
  padding: var(--cl-space-4) !important;
  border: 1px solid var(--cl-border) !important;
  border-radius: var(--cl-radius-md) !important;
  background: var(--cl-bg-soft) !important;
  box-shadow: none !important;
  overflow: hidden !important;
  box-sizing: border-box !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group)
  [data-testid="stHorizontalBlock"] {
  gap: 0.65rem !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-panel-settings-group)
  .cutterlab-panel-section-title {
  margin: 0 0 0.75rem !important;
}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-panel-section-title {
  font-size: var(--cl-text-sm);
  font-weight: 700;
  text-transform: none;
  letter-spacing: -0.01em;
  color: var(--cl-text);
  margin: 0 0 0.5rem 0;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stVerticalBlock"]:has(.cutterlab-panel-settings-group)
  .cutterlab-panel-section-title {
  margin: 0 0 0.5rem 0 !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stVerticalBlock"]:has(.cutterlab-panel-settings-group)
  [data-testid="stHorizontalBlock"] {
  gap: 0.5rem !important;
}
@media (max-width: 768px) {
  [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone) {
    padding: 0.875rem !important;
    gap: 0.75rem !important;
  }
  [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
    > [data-testid="stElementContainer"]:has(.cl-final-bottom-row)
    + [data-testid="stHorizontalBlock"],
  [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
    > [data-testid="stElementContainer"]:has(.cutterlab-panel-row-actions)
    + [data-testid="stHorizontalBlock"] {
    grid-template-columns: 1fr !important;
    gap: 0.625rem !important;
  }
}

/* Réglages rapides empilés (mobile) */
[data-testid="stElementContainer"]:has(.cutterlab-panel-settings-stacked) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-settings-stacked)
  [data-testid="stSelectbox"],
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-settings-stacked)
  [data-testid="stNumberInput"] {
  width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-settings-stacked)
  [data-testid="stElementContainer"]:has([data-testid="stSelectbox"]),
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-settings-stacked)
  [data-testid="stElementContainer"]:has([data-testid="stNumberInput"]) {
  margin-bottom: 0.35rem !important;
}
[data-testid="stVerticalBlock"]:has(.cutterlab-panel-settings-stacked)
  [data-testid="stHorizontalBlock"]:has(.cutterlab-size-step)
  > [data-testid="stColumn"]:has(.cutterlab-size-step) [data-testid="stButton"] {
  margin-top: 0 !important;
}

/* Petits détails — marqueur layout (masqué visuellement) */
.cutterlab-fine-details-toggle {
  display: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stElementContainer"]:has([data-testid="stToggle"]) {
  margin-top: 0.35rem !important;
  max-width: 16rem !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] {
  width: 100% !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] [data-testid="stWidgetLabel"] label {
  text-transform: none !important;
  letter-spacing: 0 !important;
  white-space: nowrap !important;
  font-size: var(--cl-text-sm) !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] label[data-baseweb="checkbox"] {
  white-space: nowrap !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] label[data-baseweb="checkbox"] > div:first-child,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] [role="switch"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] [role="checkbox"] {
  background-color: var(--cl-border-strong) !important;
  border: none !important;
  box-shadow: none !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] label[data-baseweb="checkbox"][aria-checked="true"] > div:first-child,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] [role="switch"][aria-checked="true"],
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] [role="checkbox"][aria-checked="true"] {
  background-color: var(--cl-accent) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stToggle"] label[data-baseweb="checkbox"] > div:last-child {
  background-color: var(--cl-surface) !important;
  box-shadow: 0 1px 3px rgba(28, 25, 23, 0.12) !important;
}

[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  .cutterlab-section-heading {
  font-size: var(--cl-text-sm);
  font-weight: 700;
  color: var(--cl-text);
  margin: 0;
  line-height: 1.3;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload)
  [data-testid="stWidgetLabel"] p,
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cutterlab-creation-stage):has(.sa-stage-upload)
  [data-testid="stWidgetLabel"] label {
  font-size: var(--cl-text-sm) !important;
  font-weight: 600 !important;
  color: var(--cl-muted) !important;
}
[data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
  [data-testid="stElementContainer"]:has([data-testid="stDownloadButton"]) {
  margin-top: 0 !important;
}
@media (max-width: 768px) {
  [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
    [data-testid="stColumn"]:has(.cl-final-cta-card) .stButton > button[kind="primary"],
  [data-testid="stVerticalBlock"]:has(> [data-testid="stElementContainer"] .cl-final-panel-zone)
    [data-testid="stColumn"]:has(.cl-final-cta-button) .stButton > button[kind="primary"] {
    white-space: normal !important;
    line-height: 1.3 !important;
  }
}

/* ── Galerie ───────────────────────────────────────────────────────────── */
[data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"],
[data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] {
  gap: var(--cl-grid-gap) !important;
  align-items: stretch !important;
  width: 100% !important;
  flex-wrap: nowrap !important;
  margin-bottom: 0.875rem !important;
}
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-gallery-card-slot),
html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-gallery-card-slot) {
  flex: 1 1 0 !important;
  width: 0 !important;
  min-width: 0 !important;
  max-width: none !important;
  align-self: stretch !important;
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-start !important;
}
[data-testid="stElementContainer"]:has(.sa-gallery-grid),
[data-testid="stElementContainer"]:has(.cl-gallery-head-row),
[data-testid="stElementContainer"]:has(.cl-gallery-card-actions) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stColumn"]:has(.sa-gallery-card-slot) > [data-testid="stVerticalBlock"] {
  gap: 0.55rem !important;
  min-height: 0 !important;
}
[data-testid="stColumn"]:has(.sa-gallery-card-slot) > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"],
[data-testid="stColumn"]:has(.sa-gallery-card-slot) [data-testid="stElementContainer"]:has(.sa-gallery-card-slot) {
  margin: 0 !important;
  padding: 0 !important;
}
[data-testid="stColumn"]:has(.sa-gallery-card-slot) [data-testid="stElementContainer"]:has(.sa-gallery-card-slot) {
  min-height: var(--cl-gallery-card-h) !important;
}
[data-testid="stColumn"]:has(.sa-gallery-card-slot)
  [data-testid="stElementContainer"]:has(.cl-gallery-card-actions)
  + [data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] {
  gap: 0.5rem !important;
  margin: 0 !important;
  width: 100% !important;
}
[data-testid="stColumn"]:has(.sa-gallery-card-slot)
  [data-testid="stElementContainer"]:has(.cl-gallery-card-actions)
  + [data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] .stButton,
[data-testid="stColumn"]:has(.sa-gallery-card-slot)
  [data-testid="stElementContainer"]:has(.cl-gallery-card-actions)
  + [data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] .stDownloadButton {
  width: 100% !important;
  margin: 0 !important;
}
.cl-gallery-card {
  height: var(--cl-gallery-card-h) !important;
  min-height: var(--cl-gallery-card-h) !important;
  max-height: var(--cl-gallery-card-h) !important;
  box-sizing: border-box !important;
  display: flex !important;
  flex-direction: column !important;
  overflow: hidden !important;
  transition: border-color 0.15s, box-shadow 0.15s, transform 0.15s !important;
  margin: 0 !important;
  pointer-events: none !important;
}
.cl-gallery-visual {
  flex: 0 0 7rem !important;
  height: 7rem !important;
  background: var(--cl-visual-gradient) !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  font-size: 1.65rem !important;
  transition: background 0.15s !important;
}
.cl-gallery-visual--media {
  overflow: hidden !important;
  padding: 0 !important;
  font-size: 0 !important;
}
.cl-gallery-visual--media img {
  display: block !important;
  width: 100% !important;
  height: 100% !important;
  object-fit: contain !important;
  padding: 0.5rem !important;
  box-sizing: border-box !important;
}
.cl-gallery-card-copy {
  flex: 1 1 auto !important;
  display: flex !important;
  flex-direction: column !important;
  gap: 0.15rem !important;
  margin: 0 !important;
  padding: 0.45rem 0.85rem 0.2rem !important;
  min-height: 0 !important;
  overflow: hidden !important;
}
.cl-gallery-card-kicker {
  margin: 0 !important;
  padding: 0 !important;
  font-size: var(--cl-text-xs) !important;
  font-weight: 600 !important;
  color: var(--cl-muted) !important;
  line-height: 1.35 !important;
  text-transform: uppercase !important;
  letter-spacing: 0.03em !important;
}
.cl-gallery-card-title {
  margin: 0 !important;
  padding: 0 !important;
  font-size: var(--cl-text-md) !important;
  font-weight: 700 !important;
  color: var(--cl-text) !important;
  line-height: 1.35 !important;
  white-space: nowrap !important;
  overflow: hidden !important;
  text-overflow: ellipsis !important;
}
.cl-gallery-card-meta {
  margin: 0 !important;
  padding: 0 !important;
  font-size: var(--cl-text-sm) !important;
  color: var(--cl-muted) !important;
  line-height: 1.35 !important;
}
.cl-gallery-status-badge {
  display: inline-block !important;
  margin-top: var(--cl-space-1) !important;
  padding: var(--cl-space-1) var(--cl-space-2) !important;
  font-size: var(--cl-text-xs) !important;
  font-weight: 600 !important;
  color: var(--cl-text) !important;
  background: var(--cl-accent-soft) !important;
  border-radius: var(--cl-radius-sm) !important;
  line-height: 1.3 !important;
  align-self: flex-start !important;
}
.cl-gallery-action-hint {
  flex: 0 0 auto !important;
  display: block !important;
  font-weight: 600 !important;
  padding: 0 var(--cl-space-3) var(--cl-space-2) !important;
  transition: color 0.15s, transform 0.15s, opacity 0.15s !important;
}
.cl-gallery-action-hint::after {
  content: " →";
}
.cl-gallery-empty,
.cl-gallery-notice {
  text-align: center;
  margin-bottom: var(--cl-section-gap);
}
.cl-gallery-empty {
  padding: var(--cl-space-8) var(--cl-space-6);
  background: var(--cl-surface);
  border: var(--cl-card-border);
  border-radius: var(--cl-radius-md);
  box-shadow: var(--cl-shadow-card);
}
.cl-gallery-notice {
  max-width: min(100%, 28rem);
  margin-inline: auto;
}
.cl-gallery-empty p,
.cl-gallery-notice p {
  margin: 0.2rem 0 0;
  color: inherit;
  line-height: 1.4;
  font-size: inherit;
}
.cl-gallery-empty p strong,
.cl-gallery-notice p strong {
  color: var(--cl-text);
}
.cl-gallery-notice--error {
  border-color: var(--cl-alert-error-border);
  background: var(--cl-alert-error-bg);
  color: var(--cl-alert-error-text);
}
@media (max-width: 768px) {
  .cl-notice--fit {
    width: 100%;
  }
  .cl-stage-preview-ready.cl-notice--fit {
    white-space: normal;
  }
}
[data-testid="stVerticalBlock"]:has(.cl-gallery-head-row) > [data-testid="stHorizontalBlock"] {
  align-items: flex-start !important;
  gap: 1rem !important;
  margin: 0 0 0.25rem 0 !important;
}
[data-testid="stVerticalBlock"]:has(.cl-gallery-head-row)
  > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
  display: flex !important;
  flex-direction: column !important;
  justify-content: flex-start !important;
  padding-top: 1.5rem !important;
}
[data-testid="stVerticalBlock"]:has(.cl-gallery-head-row)
  > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child .stButton > button,
[data-testid="stElementContainer"]:has(.cl-gallery-page-head)
  + [data-testid="stElementContainer"]:has(.stButton) .stButton > button {
  min-height: var(--cl-btn-h, 2.75rem) !important;
  height: var(--cl-btn-h, 2.75rem) !important;
}
[data-testid="stVerticalBlock"]:has(.cl-gallery-head-row)
  > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child .stButton > button {
  white-space: nowrap !important;
}
[data-testid="stElementContainer"]:has(.cl-gallery-page-head)
  + [data-testid="stElementContainer"]:has(.stButton) {
  margin: 0 0 1rem 0 !important;
}
@media (max-width: 768px) {
  :root {
    --cl-gallery-card-h: 12.5rem;
  }
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-gallery-card-slot):empty,
  html body .stApp [data-testid="stVerticalBlock"]:has(.sa-gallery-grid) > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:has(.sa-gallery-card-slot):empty {
    display: none !important;
  }
  [data-testid="stColumn"]:has(.sa-gallery-card-slot) > [data-testid="stVerticalBlock"] {
    gap: 0.5rem !important;
  }
}

/* Dialog Contact — centré viewport, clearance safe-area */
div[data-testid="stDialog"]:has(.sa-contact-dialog) {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  padding: 1.5rem 1.5rem calc(1.5rem + var(--cl-safe-bottom)) !important;
  box-sizing: border-box !important;
}
div[data-testid="stDialog"]:has(.sa-contact-dialog) > div {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  width: 100% !important;
  min-height: 100% !important;
}
div[data-testid="stDialog"]:has(.sa-contact-dialog) div[role="dialog"] {
  margin: 0 !important;
  max-width: min(28rem, calc(100vw - 3rem)) !important;
  width: 100% !important;
  max-height: calc(100vh - 3rem - var(--cl-safe-bottom)) !important;
  overflow-y: auto !important;
  border: var(--cl-card-border) !important;
  border-radius: var(--cl-radius-md) !important;
  background: var(--cl-surface) !important;
  box-shadow: var(--cl-shadow-card) !important;
  box-sizing: border-box !important;
}

/* Dialog commande — même cohérence visuelle que Contact */
div[data-testid="stDialog"]:has(.sa-order-dialog) {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  padding: 1.5rem 1.5rem calc(1.5rem + var(--cl-safe-bottom)) !important;
  box-sizing: border-box !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) > div {
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  width: 100% !important;
  min-height: 100% !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) div[role="dialog"] {
  margin: 0 !important;
  max-width: min(30rem, calc(100vw - 2rem)) !important;
  width: 100% !important;
  max-height: calc(100vh - 3rem - var(--cl-safe-bottom)) !important;
  overflow-y: auto !important;
  border: var(--cl-card-border) !important;
  border-radius: var(--cl-radius-lg) !important;
  background: var(--cl-surface) !important;
  box-shadow: var(--cl-shadow-card) !important;
  box-sizing: border-box !important;
  padding: var(--cl-space-4) var(--cl-space-5) var(--cl-space-5) !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stModalHeader"],
div[data-testid="stDialog"]:has(.sa-order-dialog) div[role="dialog"] > div:first-child h2,
div[data-testid="stDialog"]:has(.sa-order-dialog) div[role="dialog"] h2 {
  font-size: var(--cl-text-lg) !important;
  font-weight: 700 !important;
  line-height: var(--cl-line-height-tight) !important;
  color: var(--cl-text) !important;
  margin: 0 0 0.375rem 0 !important;
  letter-spacing: -0.01em !important;
}
.cl-order-dialog-trust {
  margin: 0 0 0.2rem 0;
  max-width: 24rem;
  font-size: 0.6875rem;
  line-height: 1.45;
  font-weight: 400;
  color: var(--cl-muted);
}
.cl-order-dialog-followup {
  margin: 0 0 0.625rem 0;
  max-width: 24rem;
  font-size: 0.6875rem;
  line-height: 1.45;
  font-weight: 400;
  color: var(--cl-muted);
  opacity: 0.85;
}
.cl-order-dialog-lead {
  margin: 0 0 var(--cl-space-3);
  font-size: var(--cl-text-sm);
  line-height: var(--cl-line-height-body);
  color: var(--cl-muted);
}
div[data-testid="stDialog"]:has(.sa-order-dialog) .cl-mvp-order-trust {
  display: none !important;
}
.cl-order-dialog-fields,
.cl-order-form {
  display: none !important;
}
.cl-order-dialog-actions {
  display: block !important;
  height: 0 !important;
  width: 100% !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
  visibility: hidden !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] {
  display: flex !important;
  flex-direction: column !important;
  gap: 0.625rem !important;
  background: transparent !important;
  border: none !important;
  padding: 0 !important;
  margin: 0 !important;
  overflow: visible !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stElementContainer"]:has(.cl-order-dialog-fields),
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stElementContainer"]:has(.cl-order-form) {
  display: none !important;
  height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stElementContainer"]:has(.cl-order-dialog-actions) {
  display: block !important;
  height: auto !important;
  min-height: 0 !important;
  margin: 0.625rem 0 0 0 !important;
  padding: 1.25rem 0 0 0 !important;
  border-top: 1px solid var(--cl-border) !important;
  overflow: visible !important;
  flex: 0 0 auto !important;
  width: 100% !important;
  box-sizing: border-box !important;
  background: transparent !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stElementContainer"]:has([data-testid="stTextInput"]) {
  background: transparent !important;
  border: none !important;
  padding: 0 !important;
  margin: 0 !important;
  height: auto !important;
  min-height: 0 !important;
  max-height: none !important;
  overflow: visible !important;
  flex: 0 0 auto !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="InputInstructions"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stTextInput"] [data-testid="InputInstructions"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stCaptionContainer"]:has([data-testid="InputInstructions"]) {
  display: none !important;
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
  visibility: hidden !important;
  line-height: 0 !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stWidgetLabel"] {
  margin: 0 0 var(--cl-space-1) 0 !important;
  padding: 0 !important;
  overflow: visible !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stWidgetLabel"] p,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stWidgetLabel"] label {
  font-size: var(--cl-text-xs) !important;
  font-weight: 600 !important;
  color: var(--cl-muted) !important;
  margin: 0 !important;
  line-height: var(--cl-line-height-tight) !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stTextInput"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stTextInput"] > div,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stTextInput"] [data-baseweb="input"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stTextInput"] [data-baseweb="base-input"] {
  background: transparent !important;
  height: auto !important;
  min-height: 2.5rem !important;
  max-height: none !important;
  overflow: visible !important;
  align-items: stretch !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stTextInput"] input {
  background: #ffffff !important;
  border: 1px solid var(--cl-border-strong) !important;
  color: var(--cl-text) !important;
  height: 2.5rem !important;
  min-height: 2.5rem !important;
  max-height: none !important;
  width: 100% !important;
  padding: 0.5rem 0.75rem !important;
  border-radius: var(--cl-radius-sm) !important;
  box-shadow: none !important;
  box-sizing: border-box !important;
  line-height: 1.5 !important;
  overflow: visible !important;
  font-size: var(--cl-text-sm) !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stTextInput"] input:focus {
  border-color: var(--cl-accent) !important;
  box-shadow: 0 0 0 3px var(--cl-accent-soft) !important;
  outline: none !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]) {
  margin: 0 !important;
  padding: 0 !important;
  width: 100% !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]) {
  margin-top: 0.375rem !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stFormSubmitButton"] {
  width: 100% !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button[kind="primary"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button[data-testid="baseButton-primary"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"] {
  width: 100% !important;
  min-height: 3.125rem !important;
  padding: 0.75rem 1.25rem !important;
  font-size: var(--cl-text-md) !important;
  font-weight: 700 !important;
  border-radius: var(--cl-btn-radius) !important;
  box-sizing: border-box !important;
  background: var(--cl-accent) !important;
  border: 1.5px solid var(--cl-accent) !important;
  color: var(--cl-on-accent) !important;
  box-shadow: 0 3px 14px rgba(28, 25, 23, 0.16) !important;
  white-space: nowrap !important;
  line-height: 1.25 !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button[data-testid="baseButton-primary"]:hover,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primary"]:hover {
  background: var(--cl-accent-hover) !important;
  border-color: var(--cl-accent-hover) !important;
  color: var(--cl-on-accent) !important;
  box-shadow: 0 4px 16px rgba(28, 25, 23, 0.18) !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"] + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button[kind="secondary"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button[data-testid="baseButton-secondary"],
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondary"] {
  width: 100% !important;
  background: transparent !important;
  border: none !important;
  color: var(--cl-muted) !important;
  font-weight: 500 !important;
  font-size: var(--cl-text-sm) !important;
  min-height: 2rem !important;
  height: auto !important;
  padding: 0.25rem 0.5rem !important;
  box-shadow: none !important;
  text-decoration: underline !important;
  text-underline-offset: 0.15em !important;
}
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
  [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
  + [data-testid="stElementContainer"] + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
  [data-testid="stFormSubmitButton"] > button:hover,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button[kind="secondary"]:hover,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button[data-testid="baseButton-secondary"]:hover,
div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"] [data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-secondary"]:hover {
  background: transparent !important;
  border: none !important;
  color: var(--cl-text) !important;
  box-shadow: none !important;
}
@media (max-width: 640px) {
  div[data-testid="stDialog"]:has(.sa-order-dialog) div[role="dialog"] {
    padding: var(--cl-space-4) !important;
  }
  div[data-testid="stDialog"]:has(.sa-order-dialog) [data-testid="stForm"]
    [data-testid="stElementContainer"]:has(.cl-order-dialog-actions)
    + [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"])
    [data-testid="stFormSubmitButton"] > button {
    white-space: normal !important;
  }
}

/* ── Footer — fixed viewport + flex push (pages courtes) ─────────────── */
[data-testid="stElementContainer"]:has(.cl-footer),
[data-testid="stMarkdownContainer"]:has(.cl-footer) {
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  margin-top: auto !important;
  padding: 0 !important;
  overflow: visible !important;
  position: static !important;
  z-index: var(--cl-z-footer) !important;
  flex: 0 0 0 !important;
  pointer-events: none !important;
}
footer.cl-footer,
.cl-footer {
  position: fixed !important;
  left: 0 !important;
  right: 0 !important;
  bottom: 0 !important;
  top: auto !important;
  width: 100% !important;
  max-width: 100% !important;
  min-height: var(--cl-footer-h) !important;
  z-index: var(--cl-z-footer) !important;
  margin: 0 !important;
  padding: var(--cl-space-3) var(--cl-page-gutter) calc(var(--cl-space-3) + var(--cl-safe-bottom)) !important;
  border-top: 1px solid var(--cl-border) !important;
  background: var(--cl-bg-veil-solid) !important;
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  text-align: center;
  font-size: var(--cl-text-md);
  line-height: var(--cl-line-height-tight);
  color: var(--cl-muted);
  box-sizing: border-box;
  pointer-events: auto !important;
  isolation: isolate;
  transform: none !important;
}
.cl-footer a {
  color: var(--cl-muted) !important;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.cl-footer a:hover { color: var(--cl-text) !important; }
.cl-footer-dot { margin: 0 0.35rem; opacity: 0.4; }

/* Boutons — styles de base dans theme_css() (Phase 11.2B) */

/* Dock bas — masqué tant qu'aucun dessin n'est importé (géré côté Python) */

@media (max-width: 768px) {
  :root {
    --cl-topbar-pad-y: 0.75rem;
    --cl-topbar-step-gap: 0.625rem;
    --cl-topbar-content-gap: 1rem;
  }
  .sa-creation-title { text-align: right; margin-top: 0; }
  [data-testid="stColumn"]:has(.cl-header-nav-marker) [data-testid="stHorizontalBlock"],
  [data-testid="stColumn"]:has(.sa-nav-actions) [data-testid="stHorizontalBlock"] {
    gap: 1rem !important;
  }
  [data-testid="stColumn"]:has(.sa-nav-item-wrap) .stButton > button,
  [data-testid="stColumn"]:has(.sa-nav-item-wrap) .sa-nav-item.is-active {
    font-size: var(--cl-text-sm) !important;
  }
}
"""
