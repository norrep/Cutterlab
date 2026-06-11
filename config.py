"""
Configuration globale de Cutterlab.
Constantes, limites et chemins des dossiers de données.
"""

from pathlib import Path

# ── Application ────────────────────────────────────────────────────────────

APP_TITLE = "Cutterlab"
APP_TAGLINE = "Create tools for clay"
APP_ICON = "✂️"
APP_CAPTION = (
    "Transformez votre dessin en un vrai outil pour l'atelier — "
    "simple, sur mesure, prêt à modeler la\u00a0terre."
)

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
CUTTER_WIDTH_MAX = 300.0

STAMP_WIDTH_DEFAULT = 45.0
STAMP_WIDTH_MIN = 10.0
STAMP_WIDTH_MAX = 200.0

# ── Vectorisation image ──────────────────────────────────────────────────────

VECTORIZE_THRESHOLD_DEFAULT = 128
VECTORIZE_DENOISE_DEFAULT = 0
VECTORIZE_CONTOUR_CLEANUP_DEFAULT = 0

# ── Tarification indicative (EUR) ──────────────────────────────────────────

BASE_PRICE_CUTTER = 12.0
BASE_PRICE_STAMP = 15.0
PRICE_PER_MM_WIDTH = 0.09
FINE_DETAILS_SURCHARGE = 4.0

BASE_PRINT_MIN_CUTTER = 50
BASE_PRINT_MIN_STAMP = 60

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
