"""
Configuration globale de Cutterlab.
Constantes, limites et chemins des dossiers de données.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# ── Application ────────────────────────────────────────────────────────────

APP_TITLE = "Cutterlab"
APP_TAGLINE = "Create tools for clay"
APP_ICON = "✂️"
APP_CAPTION = (
    "Transformez votre dessin en un vrai outil pour l'atelier — "
    "simple, sur mesure, prêt à modeler la\u00a0terre."
)

# ── MVP / Feature flags ─────────────────────────────────────────────────────
#
# Ces constantes figent le périmètre fonctionnel du MVP sans supprimer de code.
# Elles servent de point de bascule unique : l'application pourra, dans une
# prochaine étape, lire ces flags pour masquer ou désactiver les entrées hors
# tunnel (boutique, projets, paiement, etc.) tout en conservant le code existant.
#
# Voir MVP_SCOPE.md pour la définition du périmètre et la règle de décision.
#
# Pour réactiver une fonctionnalité post-MVP : passer le flag concerné à True
# (et, le cas échéant, MVP_MODE à False lorsque toute la plateforme sera prête).
#
# À ce stade, MVP_MODE et les flags ENABLE_* pilotent le comportement de l'app
# (navigation, téléchargement STL, commande manuelle, outils futurs, etc.).

# Mode MVP actif : le produit cible le tunnel emporte-pièce / tampon → commande.
MVP_MODE = True

# Boutique catalogue (produits fixes, sans personnalisation).
ENABLE_SHOP = False

# Page « Mes projets » (historique, réédition — hors tunnel MVP).
#
# Désactivé en MVP : sans authentification, une galerie globale exposerait
# des commandes et fichiers visibles par tous. Le code galerie est conservé
# pour une réactivation post-MVP (comptes utilisateur).
#
# Comportement : projects_public_enabled() → ENABLE_PROJECTS and not MVP_MODE.
# En production MVP, laisser False. La sauvegarde interne (data/orders,
# e-mail admin) continue indépendamment de ce flag.
ENABLE_PROJECTS = False

# Téléchargement STL public pour l'utilisateur final (boutons « Télécharger »,
# badge « Prêt à imprimer »). Piloté par ENABLE_PUBLIC_STL_DOWNLOAD seul — pas
# d'authentification ni de compte admin.
#
# À activer uniquement en local/dev pour récupérer rapidement un STL.
# Ne pas activer en production MVP.
#
# Comportement actuel (inchangé) : public_stl_download_enabled() retourne True
# seulement si ENABLE_PUBLIC_STL_DOWNLOAD est True ET MVP_MODE est False.
# En production MVP (MVP_MODE = True), laisser False : l'interface reste orientée
# demande de commande ; le STL continue d'être généré et sauvegardé pour l'équipe
# (dossiers data/orders, pièces jointes e-mail admin).
#
# Dev local — réactiver temporairement les boutons de téléchargement :
#   1. ENABLE_PUBLIC_STL_DOWNLOAD = True  (ci-dessous)
#   2. MVP_MODE = False  (le temps du test local, puis remettre True avant commit)
# Ne jamais déployer avec ENABLE_PUBLIC_STL_DOWNLOAD = True en production MVP.
ENABLE_PUBLIC_STL_DOWNLOAD = False

# Paiement automatique (Stripe ou équivalent).
ENABLE_AUTO_PAYMENT = False

# Cartes et outils marqués « Bientôt » dans l'interface (footring, rouleau, etc.).
# True = les afficher comme à venir ; False = les masquer entièrement.
ENABLE_COMING_SOON_TOOLS = True

# Demande de commande manuelle (tunnel MVP principal).
ENABLE_MANUAL_ORDER_REQUEST = True


def public_stl_download_enabled() -> bool:
    """True si les boutons de téléchargement STL sont visibles côté utilisateur.

    Condition : ENABLE_PUBLIC_STL_DOWNLOAD and not MVP_MODE (voir commentaire
    au-dessus de ENABLE_PUBLIC_STL_DOWNLOAD pour l'usage local/dev).
    Points UI contrôlés : app._render_stl_download, app._render_gallery_card,
    app._gallery_card_html (badge « Prêt à imprimer »).
    """
    return ENABLE_PUBLIC_STL_DOWNLOAD and not MVP_MODE


def public_download_wording_visible() -> bool:
    """Libellés « Télécharger » / « Prêt à imprimer » — alias du garde download public."""
    return public_stl_download_enabled()


def projects_public_enabled() -> bool:
    """True si la page « Mes projets » est accessible côté utilisateur.

    Masqué en MVP ou si ENABLE_PROJECTS = False (1.4 / 1.4.2).
    Points UI contrôlés : navigation (_visible_nav_items), _resolve_app_view,
    _is_app_view_allowed, render_projects_view, _render_gallery_card (Rééditer).
    """
    return ENABLE_PROJECTS and not MVP_MODE


# ── Navigation & sections produit ───────────────────────────────────────────

VIEW_CREATE = "create"
VIEW_CREATION = "creation"
VIEW_SHOP = "shop"
VIEW_PROJECTS = "projects"

# Rétrocompatibilité session (anciennes valeurs app_view)
LEGACY_VIEW_HOME = "home"
LEGACY_VIEW_GALLERY = "gallery"


@dataclass(frozen=True)
class NavItem:
    id: str
    label: str
    view: str
    kind: str = "page"  # page | dialog


NAV_ITEMS: tuple[NavItem, ...] = (
    NavItem("create", "Créer", VIEW_CREATE),
    NavItem("shop", "Boutique", VIEW_SHOP),
    NavItem("projects", "Mes projets", VIEW_PROJECTS),
    NavItem("contact", "Contact", "", kind="dialog"),
)


def normalize_app_view(view: str | None) -> str:
    """Mappe les anciennes valeurs de vue vers la navigation plateforme."""
    if view in (None, LEGACY_VIEW_HOME):
        return VIEW_CREATE
    if view == LEGACY_VIEW_GALLERY:
        return VIEW_PROJECTS
    return view


# ── Boutique (placeholder — pas de panier ni paiement) ───────────────────────

@dataclass(frozen=True)
class ShopCategory:
    id: str
    label: str
    description: str


@dataclass(frozen=True)
class ShopProduct:
    id: str
    category_id: str
    name: str
    description: str
    icon: str = "📦"


SHOP_CATEGORIES: tuple[ShopCategory, ...] = (
    ShopCategory(
        "ribs",
        "Ribs standards",
        "Profils fixes prêts à l'emploi pour le tournage.",
    ),
    ShopCategory(
        "textures",
        "Textures & empreintes",
        "Motifs et surfaces pour estampage et décoration.",
    ),
    ShopCategory(
        "modeling",
        "Accessoires de modelage",
        "Outils et petits accessoires pour le travail à la main.",
    ),
    ShopCategory(
        "kits",
        "Kits d'atelier",
        "Ensembles pratiques pour équiper ou débuter en céramique.",
    ),
)

SHOP_PRODUCTS: tuple[ShopProduct, ...] = (
    ShopProduct(
        "rib_soft_standard",
        "ribs",
        "Rib souple standard",
        "Profil souple polyvalent pour affiner courbes et parois.",
        icon="🌊",
    ),
    ShopProduct(
        "rib_rigid_wide",
        "ribs",
        "Rib rigide large",
        "Grande surface pour casser une ligne nette sur une forme tournée.",
        icon="⌒",
    ),
    ShopProduct(
        "texture_fine_comb",
        "textures",
        "Peigne texture fine",
        "Petits traits réguliers pour bordures et détails.",
        icon="▦",
    ),
    ShopProduct(
        "texture_organic_plate",
        "textures",
        "Plaque texture organique",
        "Empreinte naturelle pour fonds de pièces décoratives.",
        icon="🍃",
    ),
    ShopProduct(
        "kit_starter_clay",
        "kits",
        "Kit démarrage outils terre",
        "L'essentiel pour débuter le modelage et tester Cutterlab.",
        icon="🎁",
    ),
    ShopProduct(
        "workshop_drying_rack",
        "modeling",
        "Support de séchage",
        "Range vos pièces à plat pendant le séchage.",
        icon="🧱",
    ),
)

SHOP_LEAD = (
    "Accessoires et produits fixes pour l'atelier — "
    "sans personnalisation, disponibles prochainement."
)

# ── Contact / feedback ───────────────────────────────────────────────────────

CONTACT_TITLE = "Aidez-nous à améliorer Cutterlab"
CONTACT_LEAD = (
    "Un bug, une idée d'outil ou envie de tester une nouveauté ?"
)
CONTACT_EMAIL_CTA = "Écrire par e-mail"
CONTACT_FORM_CTA = "Remplir le formulaire"
NOTIFY_TOOL_CTA = "Être prévenu"
NOTIFY_SHOP_CTA = "Me prévenir"
CREATE_TOOL_CTA = "Créer"

# Type d'outil par défaut (moteur cutter / stamp)
DEFAULT_PRODUCT_TYPE = "cutter"
DEFAULT_TOOL_ID = "cutter"

# ── Feedback utilisateur ─────────────────────────────────────────────────────

FEEDBACK_EMAIL = "clement@doze-studio.com"
FEEDBACK_FORM_URL = ""

COMING_SOON_MESSAGE = (
    "Cet outil arrive bientôt. Vous pouvez nous dire si vous voulez "
    "le tester en priorité."
)

# ── Largeurs (mm) ────────────────────────────────────────────────────────────

CUTTER_WIDTH_DEFAULT = 80.0
CUTTER_WIDTH_MIN = 10.0
CUTTER_WIDTH_MAX = 250.0

STAMP_WIDTH_DEFAULT = 45.0
STAMP_WIDTH_MIN = 10.0
STAMP_WIDTH_MAX = 200.0

# ── Vectorisation image ──────────────────────────────────────────────────────

VECTORIZE_THRESHOLD_DEFAULT = 128
VECTORIZE_DENOISE_DEFAULT = 0
VECTORIZE_CONTOUR_CLEANUP_DEFAULT = 0

# ── Tarification indicative (EUR, TTC, hors frais de port) ─────────────────

PRICE_FLOOR_EUR = 8.0
PRICE_MIN_PUBLIC_EUR = 8.90
PRICE_MAX_AUTO_EUR = 24.90
FINE_DETAILS_SURCHARGE = 1.0
CUTTER_STANDARD_WIDTH_MM = 80.0
STAMP_STANDARD_WIDTH_MM = 60.0

# Legacy (remplacé par barèmes par paliers dans core/pricing.py)
BASE_PRICE_CUTTER = 12.0
BASE_PRICE_STAMP = 15.0
PRICE_PER_MM_WIDTH = 0.09

BASE_PRINT_MIN_CUTTER = 50
BASE_PRINT_MIN_STAMP = 60

# ── Preview 3D — mode de rendu Plotly (interne, config.py uniquement) ───────
#
# Défaut validé : PREVIEW_RENDER_MODE = "studio"
# Revenir au rendu historique : PREVIEW_RENDER_MODE = "current"
# Fallback sécurité : mode inconnu ou erreur de rendu → "current"

# Phase 1 — GLB dérivé du mesh fabrication (pas de rebuild Hero).
# Désactivé tant que single_product_mesh n'est pas validé visuellement en Atelier.
PREVIEW_SINGLE_MESH_SOURCE = False

# Phase 2 — pipeline preview :
#   "legacy" | "single_source_regions" | "single_product_mesh" | "production_mesh_static"
# Défaut public : legacy (dernier chemin visuellement stable).
# Override local dev uniquement : CUTTERLAB_PREVIEW_PIPELINE_MODE (voir workshop-python.ts).
# production_mesh_static : mesh B3 fidèle — GLB product unique, viewer statique Atelier.
# single_product_mesh : dev-only via override explicite ou page /workshop/dev-preview-compare.
import os as _os

_PREVIEW_PIPELINE_ENV = _os.environ.get("CUTTERLAB_PREVIEW_PIPELINE_MODE", "").strip()
PREVIEW_PIPELINE_MODE = (
    _PREVIEW_PIPELINE_ENV
    if _PREVIEW_PIPELINE_ENV
    in ("legacy", "single_source_regions", "single_product_mesh", "production_mesh_static")
    else "legacy"
)

PREVIEW_RENDER_MODE = "studio"
PREVIEW_RENDER_MODES = {
    "current": "Rendu actuel (line art blanc + contour noir) — secours et retour arrière",
    "studio": "Rendu vendeur — fond clair, cadrage serré, aspect premium (défaut)",
    "technical": "Rendu fabrication — contraste fort, cote lisible",
    "clay": "Rendu chaleureux — teinte céramique / atelier",
}

# ── Chemins de données ───────────────────────────────────────────────────────

# Racine du projet (dossier contenant app.py)
PROJECT_ROOT = Path(__file__).resolve().parent

DATA_DIR = PROJECT_ROOT / "data"
ORDERS_DIR = DATA_DIR / "orders"
PREVIEWS_DIR = DATA_DIR / "previews"
GENERATED_STL_DIR = DATA_DIR / "generated_stl"
TEMP_DIR = DATA_DIR / "temp"

ASSETS_DIR = PROJECT_ROOT / "assets"
EXAMPLES_DIR = PROJECT_ROOT / "examples"


def ensure_data_dirs() -> None:
    """Crée les dossiers data/ s'ils n'existent pas encore."""
    for folder in (
        DATA_DIR,
        ORDERS_DIR,
        PREVIEWS_DIR,
        GENERATED_STL_DIR,
        TEMP_DIR,
        ASSETS_DIR,
        EXAMPLES_DIR,
    ):
        folder.mkdir(parents=True, exist_ok=True)
