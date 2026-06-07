"""
Application web Cutterlab (Streamlit).
Une page fluide : import → préparation → outil → génération.
"""

from __future__ import annotations

import base64
import os
import tempfile
from io import BytesIO

import streamlit as st
from PIL import Image
from streamlit_cropper import st_cropper

from cutter_engine import (
    CutterParams,
    build_params_from_simple as build_cutter_preset,
    build_preview_figure as build_cutter_preview,
    generate_cutter,
    mesh_to_stl_bytes,
)
from image_vectorizer import (
    VectorizeSettings,
    bgr_to_rgb,
    pil_to_bgr,
    polygons_to_svg,
    vectorize_cropped_image,
)
from stamp_engine import (
    NECK_TOP_SCALE_PRESETS,
    STAMP_MODE_FULL,
    STAMP_MODE_OUTLINE,
    StampParams,
    build_params_from_simple as build_stamp_preset,
    build_preview_figure as build_stamp_preview,
    generate_stamp,
)

OVERHANG_ANGLE_PRESETS = {"35°": 35.0, "45°": 45.0, "55°": 55.0}
STAMP_MODE_UI = {"Motif plein": STAMP_MODE_FULL, "Contour": STAMP_MODE_OUTLINE}


# ---------------------------------------------------------------------------
# Session
# ---------------------------------------------------------------------------


def _init_session() -> None:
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
        "product_type": "cutter",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _clear_stl() -> None:
    for key in ("mesh", "info", "stl_bytes", "generated_fingerprint"):
        st.session_state.pop(key, None)


def _reset_motif() -> None:
    st.session_state.contour_ready = False
    st.session_state.motif_svg_bytes = None
    st.session_state.vector_fingerprint = None
    _clear_stl()


def _reset_all() -> None:
    _reset_motif()
    st.session_state.config_fingerprint = None


def _svg_preview_html(svg_bytes: bytes) -> str:
    encoded = base64.b64encode(svg_bytes).decode("ascii")
    return (
        '<div style="text-align:center;background:#fafafa;padding:12px;'
        'border-radius:8px;margin:8px 0;">'
        f'<img src="data:image/svg+xml;base64,{encoded}" '
        'style="max-width:100%;max-height:280px;" alt="Motif"/>'
        "</div>"
    )


def _invalidate_stl_if_config_changed(fp: str) -> None:
    if (
        st.session_state.get("generated_fingerprint")
        and fp != st.session_state.generated_fingerprint
    ):
        _clear_stl()


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Cutterlab",
    page_icon="✂️",
    layout="centered",
    initial_sidebar_state="collapsed",
)
_init_session()

st.title("Cutterlab")
st.caption("Emporte-pièces et tampons céramiques — importez, réglez, imprimez.")

# ── 1. Importer ──────────────────────────────────────────────────────────

st.subheader("Importer le motif")

source_label = st.radio(
    "Format",
    ["Fichier SVG", "Image PNG / JPG"],
    horizontal=True,
    index=1 if st.session_state.source_type == "image" else 0,
    label_visibility="collapsed",
)
is_image = source_label.startswith("Image")
new_type = "image" if is_image else "svg"

if st.session_state.source_type and st.session_state.source_type != new_type:
    st.session_state.file_bytes = None
    st.session_state.file_key = None
    _reset_all()

uploaded = st.file_uploader(
    "Déposez votre fichier",
    type=["png", "jpg", "jpeg"] if is_image else ["svg"],
    label_visibility="collapsed",
)

if uploaded is not None:
    data = uploaded.getvalue()
    key = f"{uploaded.name}_{len(data)}"
    if key != st.session_state.file_key:
        st.session_state.file_key = key
        st.session_state.file_name = uploaded.name
        st.session_state.file_bytes = data
        st.session_state.source_type = new_type
        _reset_all()

if not st.session_state.file_bytes:
    st.info("Déposez un SVG ou une image pour commencer.")
    st.stop()

file_bytes = st.session_state.file_bytes
motif_ready = False

# ── 2. Préparer ──────────────────────────────────────────────────────────

st.subheader("Préparer le motif")

if st.session_state.source_type == "svg":
    st.markdown(_svg_preview_html(file_bytes), unsafe_allow_html=True)
    st.session_state.motif_svg_bytes = file_bytes
    st.session_state.contour_ready = True
    motif_ready = True
    st.success("Motif prêt")

else:
    pil_source = Image.open(BytesIO(file_bytes)).convert("RGB")
    st.caption("Recadrez autour de votre dessin.")
    cropped_pil = st_cropper(
        pil_source,
        realtime_update=True,
        aspect_ratio=None,
        box_color="#00C853",
        return_type="image",
    )

    c1, c2 = st.columns(2)
    with c1:
        use_otsu = st.checkbox("Détection automatique du trait", value=True)
        threshold = st.slider("Détection du trait", 0, 255, 128, disabled=use_otsu)
        invert = st.checkbox("Inverser noir / blanc", value=False)
    with c2:
        auto_trim = st.checkbox("Rogner les marges blanches", value=True)
        denoise = st.slider("Nettoyer les petits défauts", 0, 8, 2)
        smooth = st.slider("Lisser le contour", 0, 8, 3)
    simplify = st.slider("Simplification du contour", 0.2, 8.0, 1.0, 0.2)

    settings = VectorizeSettings(
        threshold=threshold,
        use_otsu=use_otsu,
        invert=invert,
        denoise=denoise,
        smooth=smooth,
        simplify=simplify,
        auto_trim=auto_trim,
    )
    thumb = cropped_pil.resize((64, 64))
    fp = (
        f"{st.session_state.file_key}:{hash(thumb.tobytes())}:"
        f"{settings.threshold}:{settings.use_otsu}:{settings.invert}:"
        f"{settings.denoise}:{settings.smooth}:{settings.simplify}:{settings.auto_trim}"
    )
    if (
        st.session_state.contour_ready
        and st.session_state.vector_fingerprint
        and fp != st.session_state.vector_fingerprint
    ):
        st.session_state.contour_ready = False
        st.session_state.motif_svg_bytes = None
        _clear_stl()

    try:
        result = vectorize_cropped_image(pil_to_bgr(cropped_pil), settings)
    except Exception as err:
        st.error(f"Vectorisation impossible : {err}")
        st.stop()

    col_a, col_b = st.columns(2)
    with col_a:
        st.caption("Dessin")
        st.image(bgr_to_rgb(result.cropped_bgr), use_container_width=True)
    with col_b:
        st.caption("Contour")
        st.image(bgr_to_rgb(result.preview_contour_bgr), use_container_width=True)
    st.caption(f"{result.point_count} points · ~{result.contour_area_px:.0f} px²")

    if st.session_state.contour_ready:
        st.success("✓ Contour prêt")
    elif st.button("Utiliser ce contour", type="primary", use_container_width=True):
        st.session_state.motif_svg_bytes = polygons_to_svg(
            [result.main_polygon]
        ).encode("utf-8")
        st.session_state.contour_ready = True
        st.session_state.vector_fingerprint = fp
        _clear_stl()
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

st.subheader("Réglages")

fine_details = st.toggle("Détails fins", value=False)

if st.session_state.product_type == "cutter":
    width_mm = st.number_input("Largeur utile (mm)", 10.0, 300.0, 80.0, 1.0)
    c1, c2 = st.columns(2)
    with c1:
        depth = st.selectbox("Profondeur", ["Faible", "Standard", "Profonde"], index=1)
    with c2:
        solidity = st.selectbox("Solidité", ["Fine", "Standard", "Renforcée"], index=1)

    preset = build_cutter_preset(depth, solidity, fine_details)
    with st.expander("Paramètres avancés", expanded=False):
        adv_blade_thickness = st.slider(
            "Finesse de coupe (mm)", 0.5, 3.0, preset.blade_thickness, 0.1
        )
        adv_blade_height = st.slider(
            "Profondeur de coupe (mm)", 5.0, 25.0, preset.blade_height, 0.5
        )
        adv_base_height = st.slider(
            "Hauteur du pied (mm)", 1.0, 10.0, preset.base_height, 0.5
        )
        adv_rim_thickness = st.slider(
            "Épaisseur poignée (mm)", 2.0, 8.0, preset.rim_thickness, 0.5
        )
        adv_rim_height = st.slider(
            "Hauteur poignée (mm)", 2.0, 10.0, preset.rim_height, 0.5
        )
        adv_rib_width = st.slider(
            "Largeur renforts (mm)", 1.0, 5.0, preset.rib_width, 0.5
        )
        adv_rib_extend = st.slider(
            "Hauteur renforts (mm)", 2.0, 12.0, preset.rib_extend_below, 0.5
        )
        adv_samples = st.slider("Qualité des courbes", 50, 500, preset.samples, 10)

    params = CutterParams(
        blade_thickness=adv_blade_thickness,
        blade_height=adv_blade_height,
        base_height=adv_base_height,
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
        f"{adv_blade_thickness}:{adv_blade_height}:{adv_base_height}:"
        f"{adv_rim_thickness}:{adv_rim_height}:{adv_rib_width}:"
        f"{adv_rib_extend}:{adv_samples}"
    )

else:
    width_mm = st.number_input("Largeur d'empreinte (mm)", 10.0, 200.0, 45.0, 1.0)
    stamp_type = st.radio(
        "Type de tampon",
        list(STAMP_MODE_UI.keys()),
        horizontal=True,
    )
    stamp_mode = STAMP_MODE_UI[stamp_type]
    c1, c2 = st.columns(2)
    with c1:
        relief = st.selectbox("Relief", ["Faible", "Standard", "Profond"], index=1)
    with c2:
        handle_size = st.selectbox("Poignée", ["Standard", "Large"], index=0)

    preset = build_stamp_preset(stamp_mode, relief, handle_size, fine_details)
    with st.expander("Paramètres avancés", expanded=False):
        adv_relief = st.slider(
            "Hauteur relief plein (mm)", 0.5, 4.0, preset.relief_height, 0.1
        )
        adv_outline_h = st.slider(
            "Hauteur contour (mm)", 1.5, 6.0, preset.outline_height, 0.1
        )
        adv_outline_w = st.slider(
            "Épaisseur paroi contour (mm)", 0.8, 3.0, preset.outline_wall_thickness, 0.1
        )
        adv_head = st.slider(
            "Épaisseur base / tête (mm)", 3.0, 8.0, preset.head_thickness, 0.5
        )
        adv_neck = st.slider(
            "Hauteur transition (mm)", 4.0, 14.0, preset.neck_height, 0.5
        )
        neck_w = st.selectbox(
            "Largeur transition", list(NECK_TOP_SCALE_PRESETS.keys()), index=1
        )
        adv_neck_scale = st.slider(
            "Échelle haut du col", 0.5, 0.95, NECK_TOP_SCALE_PRESETS[neck_w], 0.05
        )
        adv_handle_d = st.slider(
            "Diamètre poignée (mm)", 18.0, 40.0, preset.handle_diameter, 1.0
        )
        adv_handle_h = st.slider(
            "Hauteur poignée (mm)", 18.0, 45.0, preset.handle_height, 1.0
        )
        adv_overlap = st.slider(
            "Chevauchement pièces (mm)", 0.3, 1.5, preset.part_overlap, 0.05
        )
        adv_samples = st.slider("Précision SVG", 50, 500, preset.samples, 10)
        adv_smooth = st.slider(
            "Adoucissement relief (mm)", 0.0, 1.0, preset.smooth_radius, 0.05
        )
        overhang = st.selectbox(
            "Angle max surplomb", list(OVERHANG_ANGLE_PRESETS.keys()), index=1
        )
        adv_auto_neck = st.toggle("Hauteur transition auto", value=True)

    params = StampParams(
        stamp_mode=stamp_mode,
        relief_height=adv_relief,
        outline_height=adv_outline_h,
        outline_wall_thickness=adv_outline_w,
        head_thickness=adv_head,
        neck_height=adv_neck,
        neck_top_scale=adv_neck_scale,
        handle_diameter=adv_handle_d,
        handle_height=adv_handle_h,
        handle_size=handle_size,
        part_overlap=adv_overlap,
        smooth_radius=adv_smooth,
        samples=adv_samples,
        max_overhang_angle=OVERHANG_ANGLE_PRESETS[overhang],
        auto_neck_height=adv_auto_neck,
        head_margin=preset.head_margin,
        outline_smooth_radius=preset.outline_smooth_radius,
        min_feature_area=preset.min_feature_area,
    )
    config_fp = (
        f"s:{stamp_mode}:{width_mm}:{relief}:{handle_size}:{fine_details}:"
        f"{adv_relief}:{adv_outline_h}:{adv_outline_w}:{adv_head}:{adv_neck}:"
        f"{adv_neck_scale}:{adv_handle_d}:{adv_handle_h}:{adv_overlap}:"
        f"{adv_samples}:{adv_smooth}:{overhang}:{adv_auto_neck}"
    )

st.session_state.config_fingerprint = config_fp
_invalidate_stl_if_config_changed(config_fp)

# ── 5. Génération ────────────────────────────────────────────────────────

st.divider()
st.subheader("Générer")

if st.button("Générer le fichier 3D", type="primary", use_container_width=True):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg") as tmp:
        tmp.write(st.session_state.motif_svg_bytes)
        svg_path = tmp.name
    try:
        with st.spinner("Création en cours…"):
            if st.session_state.product_type == "cutter":
                mesh, info = generate_cutter(
                    svg_path,
                    params,
                    target_cutting_width_mm=width_mm,
                    depth_label=depth,
                    solidity_label=solidity,
                )
            else:
                mesh, info = generate_stamp(
                    svg_path,
                    params,
                    target_imprint_width_mm=width_mm,
                    relief_label=relief,
                    handle_label=handle_size,
                )
            st.session_state.mesh = mesh
            st.session_state.info = info
            st.session_state.stl_bytes = mesh_to_stl_bytes(mesh)
            st.session_state.generated_fingerprint = config_fp
    except Exception as err:
        st.error(f"Génération impossible : {err}")
    finally:
        if os.path.exists(svg_path):
            os.remove(svg_path)

if "mesh" not in st.session_state:
    st.stop()

info = st.session_state.info
is_cutter = st.session_state.product_type == "cutter"

st.markdown("#### Résumé")
if is_cutter:
    st.markdown(f"**Emporte-pièce** · {info.cutting_width_mm:.0f} mm · hauteur {info.total_height:.0f} mm")
    preview_fn = build_cutter_preview
    frame = info.cutting_frame_origin
    stl_name = "cutterlab.stl"
else:
    kind = "Motif plein" if info.stamp_mode == STAMP_MODE_FULL else "Contour"
    st.markdown(
        f"**Tampon** ({kind}) · {info.imprint_width_mm:.0f} mm · "
        f"hauteur {info.total_height:.1f} mm"
    )
    preview_fn = build_stamp_preview
    frame = info.imprint_frame_origin
    stl_name = "cutterlab_stamp.stl"

if info.watertight:
    st.success("Fichier 3D valide — prêt pour Bambu Studio")
else:
    st.warning("Vérifiez le fichier dans votre slicer avant impression")

st.download_button(
    "Télécharger le STL",
    data=st.session_state.stl_bytes,
    file_name=stl_name,
    mime="application/octet-stream",
    type="primary",
    use_container_width=True,
)

st.plotly_chart(preview_fn(st.session_state.mesh, frame), use_container_width=True)
