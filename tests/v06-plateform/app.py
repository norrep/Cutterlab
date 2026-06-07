"""
Application web Cutterlab (Streamlit).
Interface utilisateur uniquement — logique métier dans config, presets, order_system.
"""

from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image
from streamlit_cropper import st_cropper

import config
from cutter_engine import CutterParams
from image_vectorizer import (
    VectorizeSettings,
    bgr_to_rgb,
    pil_to_bgr,
    polygons_to_svg,
    vectorize_cropped_image,
)
from order_system import (
    GenerationSummary,
    create_tool_order,
    list_orders,
    update_order_customer,
)
from preview_helpers import (
    PREVIEW_FIGURE_HEIGHT,
    build_clean_preview_figure,
    build_debug_preview_figure,
)
from svg_utils import load_scaled_polygons_from_bytes
from presets import (
    DEPTH_OPTIONS,
    DEFAULT_DEPTH_INDEX,
    DEFAULT_HANDLE_INDEX,
    DEFAULT_RELIEF_INDEX,
    DEFAULT_SOLIDITY_INDEX,
    FINE_DETAILS_DEFAULT,
    HANDLE_SIZE_OPTIONS,
    RELIEF_OPTIONS,
    SOLIDITY_OPTIONS,
    STAMP_TYPE_OPTIONS,
    build_cutter_preset,
    build_stamp_preset,
    product_type_label,
)
from stamp_engine import StampParams

# ---------------------------------------------------------------------------
# État de session Streamlit
# ---------------------------------------------------------------------------


def _init_session() -> None:
    """Initialise les clés de session au premier chargement."""
    defaults = {
        "source_type": None,
        "file_key": None,
        "file_name": None,
        "file_bytes": None,
        "contour_ready": False,
        "motif_svg_bytes": None,
        "vector_fingerprint": None,
        "config_fingerprint": None,
        "generated_fingerprint": None,
        "product_type": config.DEFAULT_PRODUCT_TYPE,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _clear_generation() -> None:
    """Efface le résultat de génération quand la config change."""
    for key in (
        "generation",
        "generated_fingerprint",
        "order_confirmed",
        "customer_prenom",
    ):
        st.session_state.pop(key, None)


def _reset_motif() -> None:
    st.session_state.contour_ready = False
    st.session_state.motif_svg_bytes = None
    st.session_state.vector_fingerprint = None
    _clear_generation()


def _reset_all() -> None:
    _reset_motif()
    st.session_state.config_fingerprint = None


def detect_uploaded_file_type(uploaded_file) -> str:
    """
    Détecte le type de fichier uploadé.
    Retourne : "svg", "image" ou "unknown".
    """
    name = (uploaded_file.name or "").lower()
    mime = (getattr(uploaded_file, "type", None) or "").lower()

    if name.endswith(".svg") or mime == "image/svg+xml":
        return "svg"

    if name.endswith((".png", ".jpg", ".jpeg")) or mime in (
        "image/png",
        "image/jpeg",
        "image/jpg",
    ):
        return "image"

    return "unknown"


def _infer_source_type_from_name(file_name: str | None) -> str | None:
    """Secours si source_type absent (session ancienne)."""
    if not file_name:
        return None
    name = file_name.lower()
    if name.endswith(".svg"):
        return "svg"
    if name.endswith((".png", ".jpg", ".jpeg")):
        return "image"
    return None


def _svg_preview_html(svg_bytes: bytes) -> str:
    encoded = base64.b64encode(svg_bytes).decode("ascii")
    return (
        '<div style="text-align:center;background:#fafafa;padding:12px;'
        'border-radius:8px;margin:8px 0;">'
        f'<img src="data:image/svg+xml;base64,{encoded}" '
        'style="max-width:100%;max-height:280px;" alt="Motif"/>'
        "</div>"
    )


def _invalidate_generation_if_config_changed(fp: str) -> None:
    if (
        st.session_state.get("generated_fingerprint")
        and fp != st.session_state.generated_fingerprint
    ):
        _clear_generation()


# ---------------------------------------------------------------------------
# Composants UI réutilisables
# ---------------------------------------------------------------------------


def _build_tool_preview(summary: GenerationSummary, show_internal: bool):
    """Vue produit (défaut) ou vue technique avec composants séparés."""
    if summary.mesh is None or summary.info is None:
        return summary.preview_figure

    if summary.product_type == "cutter":
        from cutter_engine import prepare_mesh_for_preview

        frame_origin = summary.info.cutting_frame_origin
        flip_y = True
    else:
        from stamp_engine import prepare_mesh_for_preview

        frame_origin = summary.info.imprint_frame_origin
        flip_y = False

    if show_internal:
        overlays = None
        svg_bytes = st.session_state.get("motif_svg_bytes")
        if svg_bytes:
            try:
                overlays = load_scaled_polygons_from_bytes(
                    svg_bytes, summary.width_mm, summary.product_type
                )
            except Exception:
                pass
        return build_debug_preview_figure(
            summary.mesh,
            frame_origin,
            prepare_mesh_for_preview,
            overlay_polygons=overlays,
            flip_y=flip_y,
            height=PREVIEW_FIGURE_HEIGHT,
        )

    return build_clean_preview_figure(
        summary.mesh,
        frame_origin,
        prepare_mesh_for_preview,
        height=PREVIEW_FIGURE_HEIGHT,
    )


def render_generation_summary(summary: GenerationSummary) -> None:
    """Carte résumé affichée après « Créer mon outil »."""
    st.markdown("#### Votre outil est prêt")

    valid_label = "Prêt à fabriquer ✓" if summary.watertight else "À vérifier"
    tool_label = product_type_label(summary.product_type)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Largeur", f"{summary.width_mm:.0f} mm")
    with c2:
        st.metric("Hauteur", f"{summary.height_mm:.0f} mm")
    with c3:
        st.metric("Prix estimé", f"{summary.price_eur:.2f} €")

    c4, c5 = st.columns(2)
    with c4:
        st.metric("Type d'outil", tool_label)
    with c5:
        st.metric("Validité", valid_label)

    if summary.watertight:
        st.success("Votre outil est prêt à fabriquer.")
    else:
        st.warning("Votre outil mérite un coup d'œil avant fabrication.")

    if summary.mesh is not None or summary.preview_figure:
        show_internal = st.toggle("Voir la structure interne", value=False)
        preview_fig = _build_tool_preview(summary, show_internal)
        if preview_fig:
            st.plotly_chart(preview_fig, use_container_width=True)


def render_order_history(limit: int = 5) -> None:
    """Affiche les dernières générations — base pour une future galerie."""
    orders = list_orders(limit=limit)
    if not orders:
        return

    with st.expander("Mes derniers essais", expanded=False):
        for item in orders:
            cols = st.columns([1, 3, 2])
            with cols[0]:
                if item.preview_path:
                    st.image(str(item.preview_path), use_container_width=True)
                else:
                    st.caption("—")
            with cols[1]:
                st.markdown(f"**{item.product_label}** · {item.width_mm:.0f} mm")
            with cols[2]:
                status = "Commandé" if item.status == "ordered" else "Brouillon"
                valid = "Prêt" if item.watertight else "À vérifier"
                st.caption(f"{status} · {valid}")


def render_order_form(order_dir: Path) -> None:
    """Formulaire de commande (email + prénom)."""
    if st.session_state.get("order_confirmed"):
        st.success(
            f"Commande enregistrée — merci {st.session_state.get('customer_prenom', '')} ! "
            "Nous vous recontacterons par e-mail."
        )
        return

    st.subheader("Commander cet outil")
    st.caption("Laissez vos coordonnées pour que nous préparions votre outil.")

    with st.form("order_form"):
        prenom = st.text_input("Prénom")
        email = st.text_input("E-mail")
        submitted = st.form_submit_button(
            "Commander cet outil",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if not prenom.strip() or not email.strip() or "@" not in email:
            st.error("Indiquez votre prénom et une adresse e-mail valide.")
        else:
            update_order_customer(order_dir, prenom, email)
            st.session_state.order_confirmed = True
            st.session_state.customer_prenom = prenom.strip()
            st.rerun()


# ---------------------------------------------------------------------------
# Page principale
# ---------------------------------------------------------------------------

config.ensure_data_dirs()

st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=config.APP_ICON,
    layout="centered",
    initial_sidebar_state="collapsed",
)
_init_session()

st.title(config.APP_TITLE)
st.caption(config.APP_CAPTION)

render_order_history()

# ── 1. Importer ──────────────────────────────────────────────────────────

st.subheader("Importer le motif")

uploaded = st.file_uploader(
    "Déposez votre dessin ici",
    type=["svg", "png", "jpg", "jpeg"],
    label_visibility="collapsed",
)

if uploaded is not None:
    data = uploaded.getvalue()
    key = f"{uploaded.name}_{len(data)}"
    if key != st.session_state.file_key:
        detected = detect_uploaded_file_type(uploaded)
        if detected == "unknown":
            st.error("Format non reconnu. Importez un SVG, PNG ou JPG.")
            st.stop()
        st.session_state.file_key = key
        st.session_state.file_name = uploaded.name
        st.session_state.file_bytes = data
        st.session_state.source_type = detected
        _reset_all()

if not st.session_state.file_bytes:
    st.info("Déposez votre dessin pour commencer.")
    st.stop()

if not st.session_state.source_type:
    st.session_state.source_type = _infer_source_type_from_name(
        st.session_state.file_name
    )

if st.session_state.source_type not in ("svg", "image"):
    st.error("Format non reconnu. Importez un SVG, PNG ou JPG.")
    st.stop()

file_bytes = st.session_state.file_bytes
motif_ready = False

# ── 2. Préparer ──────────────────────────────────────────────────────────

st.subheader("Préparer le contour")

if st.session_state.source_type == "svg":
    st.success("Dessin vectoriel détecté")
    st.markdown(_svg_preview_html(file_bytes), unsafe_allow_html=True)
    st.session_state.motif_svg_bytes = file_bytes
    st.session_state.contour_ready = True
    motif_ready = True
    st.success("Motif prêt")

else:
    st.info("Image détectée : nous allons préparer le contour")
    pil_source = Image.open(BytesIO(file_bytes)).convert("RGB")
    st.caption("Recadrez votre dessin.")
    cropped_pil = st_cropper(
        pil_source,
        realtime_update=True,
        aspect_ratio=None,
        box_color="#00C853",
        return_type="image",
    )

    with st.expander("Ajuster la détection", expanded=False):
        use_otsu = st.checkbox(
            "Détection automatique du trait",
            value=True,
            help="Recommandé : laisse l'app choisir le meilleur contraste sur votre photo.",
        )
        threshold = st.slider(
            "Seuil de détection",
            0,
            255,
            config.VECTORIZE_THRESHOLD_DEFAULT,
            disabled=use_otsu,
            help=(
                "Uniquement si la détection auto est désactivée : "
                "plus bas = plus de pixels considérés comme dessin."
            ),
        )
        denoise = st.slider(
            "Nettoyer les petits défauts",
            0,
            8,
            config.VECTORIZE_DENOISE_DEFAULT,
            help=(
                "Sur la photo : enlève les taches, le grain et les pixels isolés "
                "avant de tracer le contour. À augmenter si l'aperçu « Contour détecté » "
                "montre des points ou des trous parasites."
            ),
        )
        contour_cleanup = st.slider(
            "Lisser le contour",
            0,
            8,
            config.VECTORIZE_CONTOUR_CLEANUP_DEFAULT,
            help="Une fois le contour détecté : supprime les petits détails et adoucit le tracé.",
        )

    settings = VectorizeSettings(
        threshold=threshold,
        use_otsu=use_otsu,
        invert=False,
        denoise=denoise,
        contour_cleanup=contour_cleanup,
        auto_trim=True,
    )
    thumb = cropped_pil.resize((64, 64))
    fp = (
        f"{st.session_state.file_key}:{hash(thumb.tobytes())}:"
        f"{settings.threshold}:{settings.use_otsu}:{settings.invert}:"
        f"{settings.denoise}:{settings.contour_cleanup}:{settings.auto_trim}"
    )
    if (
        st.session_state.contour_ready
        and st.session_state.vector_fingerprint
        and fp != st.session_state.vector_fingerprint
    ):
        st.session_state.contour_ready = False
        st.session_state.motif_svg_bytes = None
        _clear_generation()

    try:
        result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
    except Exception as err:
        st.error(f"Vectorisation impossible : {err}")
        st.stop()

    col_a, col_b = st.columns(2)
    with col_a:
        st.caption("Votre recadrage")
        st.image(bgr_to_rgb(result.cropped_bgr), use_container_width=True)
    with col_b:
        st.caption("Contour détecté")
        st.image(bgr_to_rgb(result.preview_contour_bgr), use_container_width=True)

    if st.session_state.contour_ready:
        st.success("Contour sélectionné")
    elif st.button("Utiliser ce contour", type="primary", use_container_width=True):
        st.session_state.motif_svg_bytes = polygons_to_svg(
            [result.main_polygon]
        ).encode("utf-8")
        st.session_state.contour_ready = True
        st.session_state.vector_fingerprint = fp
        _clear_generation()
        st.rerun()

    motif_ready = st.session_state.contour_ready

if not motif_ready:
    if st.session_state.source_type == "image":
        st.warning("Cliquez sur **Utiliser ce contour** pour continuer.")
    st.stop()

st.divider()

# ── 3. Choisir l'outil ───────────────────────────────────────────────────

st.subheader("Choisir l'outil")

tool = st.radio(
    "Outil",
    ["Emporte-pièce", "Tampon"],
    horizontal=True,
    index=0 if st.session_state.product_type == "cutter" else 1,
    label_visibility="collapsed",
)
st.session_state.product_type = "cutter" if tool == "Emporte-pièce" else "stamp"

# ── 4. Réglages ──────────────────────────────────────────────────────────

st.subheader("Personnaliser")

fine_details = st.toggle(
    "Détails fins",
    value=FINE_DETAILS_DEFAULT,
    help=(
        "Active une meilleure fidélité pour les petits éléments, courbes serrées "
        "et motifs délicats. Recommandé si votre dessin comporte beaucoup de détails ; "
        "sinon, laissez désactivé pour un résultat plus simple et rapide."
    ),
)

if st.session_state.product_type == "cutter":
    width_mm = st.number_input(
        "Largeur utile (mm)",
        config.CUTTER_WIDTH_MIN,
        config.CUTTER_WIDTH_MAX,
        config.CUTTER_WIDTH_DEFAULT,
        1.0,
    )
    c1, c2 = st.columns(2)
    with c1:
        depth = st.selectbox("Profondeur", DEPTH_OPTIONS, index=DEFAULT_DEPTH_INDEX)
    with c2:
        solidity = st.selectbox(
            "Solidité", SOLIDITY_OPTIONS, index=DEFAULT_SOLIDITY_INDEX
        )

    preset = build_cutter_preset(depth, solidity, fine_details)
    with st.expander("Paramètres avancés", expanded=False):
        adv_blade_thickness = st.slider(
            "Finesse de coupe (mm)",
            0.5,
            3.0,
            preset.blade_thickness,
            0.1,
            help="Épaisseur de la lame qui coupe. Plus fin = plus de détails, mais plus délicat.",
        )
        adv_blade_height = st.slider(
            "Profondeur de coupe (mm)",
            5.0,
            25.0,
            preset.blade_height,
            0.5,
            help="Profondeur de la partie qui s'enfonce dans la pâte.",
        )
        adv_rim_thickness = st.slider(
            "Épaisseur poignée (mm)",
            2.0,
            8.0,
            preset.rim_thickness,
            0.5,
            help="Épaisseur du bord que vous pressez avec la main.",
        )
        adv_rim_height = st.slider(
            "Hauteur poignée (mm)",
            2.0,
            10.0,
            preset.rim_height,
            0.5,
            help="Hauteur du rebord au-dessus de la zone de coupe.",
        )
        adv_rib_width = st.slider(
            "Largeur renforts (mm)",
            1.0,
            5.0,
            preset.rib_width,
            0.5,
            help="Épaisseur des nervures internes qui rigidifient l'outil.",
        )
        adv_rib_extend = st.slider(
            "Hauteur renforts (mm)",
            2.0,
            12.0,
            preset.rib_extend_below,
            0.5,
            help="Profondeur des renforts à l'intérieur de la forme.",
        )
        adv_samples = st.slider(
            "Qualité des courbes",
            50,
            500,
            preset.samples,
            10,
            help="Plus élevé = contours plus lisses. La valeur par défaut convient le plus souvent.",
        )

    params = CutterParams(
        blade_thickness=adv_blade_thickness,
        blade_height=adv_blade_height,
        base_height=preset.base_height,
        rim_thickness=adv_rim_thickness,
        rim_height=adv_rim_height,
        rib_width=adv_rib_width,
        rib_extend_below=adv_rib_extend,
        samples=adv_samples,
        rib_penetration=preset.rib_penetration,
        min_cavity_area=preset.min_cavity_area,
        min_cavity_width=preset.min_cavity_width,
        min_island_area=preset.min_island_area,
    )
    config_fp = (
        f"c:{width_mm}:{depth}:{solidity}:{fine_details}:"
        f"{adv_blade_thickness}:{adv_blade_height}:{preset.base_height}:"
        f"{adv_rim_thickness}:{adv_rim_height}:{adv_rib_width}:"
        f"{adv_rib_extend}:{adv_samples}"
    )
    stamp_mode = relief = handle_size = None

else:
    width_mm = st.number_input(
        "Largeur d'empreinte (mm)",
        config.STAMP_WIDTH_MIN,
        config.STAMP_WIDTH_MAX,
        config.STAMP_WIDTH_DEFAULT,
        1.0,
    )
    stamp_type = st.radio(
        "Type de tampon",
        list(STAMP_TYPE_OPTIONS.keys()),
        horizontal=True,
    )
    stamp_mode = STAMP_TYPE_OPTIONS[stamp_type]
    c1, c2 = st.columns(2)
    with c1:
        relief = st.selectbox("Relief", RELIEF_OPTIONS, index=DEFAULT_RELIEF_INDEX)
    with c2:
        handle_size = st.selectbox(
            "Poignée", HANDLE_SIZE_OPTIONS, index=DEFAULT_HANDLE_INDEX
        )

    preset = build_stamp_preset(stamp_mode, relief, handle_size, fine_details)
    with st.expander("Paramètres avancés", expanded=False):
        adv_relief = st.slider(
            "Hauteur relief plein (mm)",
            0.5,
            4.0,
            preset.relief_height,
            0.1,
            help="Hauteur du motif en relief (mode motif plein).",
        )
        adv_handle_d = st.slider(
            "Diamètre poignée (mm)",
            18.0,
            40.0,
            preset.handle_diameter,
            1.0,
            help="Largeur de la poignée que vous tenez.",
        )
        adv_samples = st.slider(
            "Précision SVG",
            50,
            500,
            preset.samples,
            10,
            help="Plus élevé = contours plus fidèles et lisses.",
        )

    params = StampParams(
        stamp_mode=stamp_mode,
        relief_height=adv_relief,
        outline_height=preset.outline_height,
        outline_wall_thickness=preset.outline_wall_thickness,
        head_thickness=preset.head_thickness,
        neck_height=preset.neck_height,
        neck_top_scale=preset.neck_top_scale,
        handle_diameter=adv_handle_d,
        handle_height=preset.handle_height,
        handle_size=handle_size,
        part_overlap=preset.part_overlap,
        smooth_radius=preset.smooth_radius,
        samples=adv_samples,
        max_overhang_angle=preset.max_overhang_angle,
        auto_neck_height=True,
        head_margin=preset.head_margin,
        outline_smooth_radius=preset.outline_smooth_radius,
        min_feature_area=preset.min_feature_area,
    )
    config_fp = (
        f"s:{stamp_mode}:{width_mm}:{relief}:{handle_size}:{fine_details}:"
        f"{adv_relief}:{preset.outline_height}:{preset.outline_wall_thickness}:"
        f"{preset.head_thickness}:{preset.neck_height}:{preset.neck_top_scale}:"
        f"{adv_handle_d}:{preset.handle_height}:{preset.part_overlap}:"
        f"{adv_samples}:{preset.smooth_radius}:{preset.max_overhang_angle}:1"
    )
    depth = solidity = None

st.session_state.config_fingerprint = config_fp
_invalidate_generation_if_config_changed(config_fp)

# ── 5. Créer & commander ─────────────────────────────────────────────────

st.divider()
st.subheader("Votre outil")

if st.button("Créer mon outil", type="primary", use_container_width=True):
    try:
        with st.spinner("Fabrication de votre outil en cours…"):
            summary = create_tool_order(
                product_type=st.session_state.product_type,
                svg_bytes=st.session_state.motif_svg_bytes,
                params=params,
                width_mm=width_mm,
                fine_details=fine_details,
                source_type=st.session_state.source_type,
                file_name=st.session_state.file_name or "motif",
                depth=depth,
                solidity=solidity,
                stamp_mode=stamp_mode,
                relief=relief,
                handle_size=handle_size,
            )
            st.session_state.generation = summary
            st.session_state.generated_fingerprint = config_fp
            st.session_state.order_confirmed = False
    except Exception as err:
        st.error(f"Impossible de créer l'outil : {err}")

if "generation" not in st.session_state:
    st.stop()

summary: GenerationSummary = st.session_state.generation
render_generation_summary(summary)

st.divider()
render_order_form(summary.order_dir)
