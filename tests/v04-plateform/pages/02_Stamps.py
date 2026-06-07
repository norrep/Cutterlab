"""
Page Streamlit — Tampons ceramiques.
"""

import os
import tempfile

import streamlit as st

from stamp_engine import (
    NECK_TOP_SCALE_PRESETS,
    STAMP_MODE_FULL,
    STAMP_MODE_OUTLINE,
    StampParams,
    build_params_from_simple,
    build_preview_figure,
    generate_stamp,
    mesh_to_stl_bytes,
)

# Presets UI (evite une dependance d'import fragile avec Streamlit)
OVERHANG_ANGLE_PRESETS = {
    "35°": 35.0,
    "45°": 45.0,
    "55°": 55.0,
}

st.set_page_config(
    page_title="Tampons — Cutterlab",
    page_icon="🪨",
    layout="centered",
)

st.title("Tampons")
st.markdown(
    "Créez un **tampon céramique** : motif plein ou contour arrondi, "
    "poignée ergonomique fixe. Impression poignée sur le plateau."
)

MODE_UI = {
    "Motif plein": STAMP_MODE_FULL,
    "Contour": STAMP_MODE_OUTLINE,
}

uploaded = st.file_uploader(
    "Votre motif (fichier SVG)",
    type=["svg"],
    help="**Motif plein** : formes remplies en relief. "
    "**Contour** : traits de contour pour marquer l'argile.",
)

if uploaded is None:
    st.info("👆 Commencez par déposer votre fichier SVG.")
    st.stop()

st.subheader("Réglages")

stamp_width = st.number_input(
    "Largeur d'empreinte (mm)",
    min_value=10.0,
    max_value=200.0,
    value=45.0,
    step=1.0,
)

stamp_type_label = st.radio(
    "Type de tampon",
    options=list(MODE_UI.keys()),
    horizontal=True,
    help="**Motif plein** : logo ou forme pleine. "
    "**Contour** : ligne de contour arrondie (sans découpe).",
)
stamp_mode = MODE_UI[stamp_type_label]

col_relief, col_handle = st.columns(2)

with col_relief:
    relief = st.selectbox(
        "Profondeur du relief",
        options=["Faible", "Standard", "Profond"],
        index=1,
        help="Motif plein : 1 à 2,5 mm. Contour : 2 à 4 mm de hauteur.",
    )

with col_handle:
    handle_size = st.selectbox(
        "Taille de poignée",
        options=["Standard", "Large"],
        index=0,
        help="Standard 24×28 mm · Large 30×32 mm (fixe).",
    )

fine_details = st.toggle("Détails fins", value=False)

preset = build_params_from_simple(stamp_mode, relief, handle_size, fine_details)

with st.expander("Paramètres avancés"):
    adv_relief = st.slider(
        "Hauteur relief plein (mm)", 0.5, 4.0, preset.relief_height, 0.1
    )
    adv_outline_h = st.slider(
        "Hauteur contour (mm)", 1.5, 6.0, preset.outline_height, 0.1
    )
    adv_outline_w = st.slider(
        "Épaisseur paroi contour (mm)",
        0.8,
        3.0,
        preset.outline_wall_thickness,
        0.1,
    )
    adv_head = st.slider(
        "Épaisseur base / tête (mm)", 3.0, 8.0, preset.head_thickness, 0.5
    )
    adv_neck = st.slider(
        "Hauteur transition (mm)", 4.0, 14.0, preset.neck_height, 0.5
    )
    neck_width_label = st.selectbox(
        "Largeur de la transition",
        options=list(NECK_TOP_SCALE_PRESETS.keys()),
        index=1,
        help="Compacte : col etroit · Standard : 75 % de la tete · Large : jonction plus ample.",
    )
    adv_neck_scale = st.slider(
        "Echelle haut du col (neck_top_scale)",
        0.50,
        0.95,
        NECK_TOP_SCALE_PRESETS[neck_width_label],
        0.05,
        help="Fraction de la forme de la tete atteinte en haut du col.",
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
        "Adoucissement relief plein (mm)", 0.0, 1.0, preset.smooth_radius, 0.05
    )
    overhang_label = st.selectbox(
        "Angle max de surplomb",
        options=list(OVERHANG_ANGLE_PRESETS.keys()),
        index=1,
        help="45° recommande pour FDM sans support.",
    )
    adv_auto_neck = st.toggle(
        "Hauteur transition auto",
        value=True,
        help="Allonge la transition si necessaire pour rester imprimable.",
    )

params = StampParams(
    stamp_mode=stamp_mode,
    relief_height=adv_relief,
    outline_height=adv_outline_h,
    outline_wall_thickness=adv_outline_w,
    head_thickness=adv_head,
    neck_height=adv_neck,
    neck_top_scale=adv_neck_scale,
    max_overhang_angle=OVERHANG_ANGLE_PRESETS[overhang_label],
    auto_neck_height=adv_auto_neck,
    handle_diameter=adv_handle_d,
    handle_height=adv_handle_h,
    handle_size=handle_size,
    part_overlap=adv_overlap,
    smooth_radius=adv_smooth,
    samples=adv_samples,
    head_margin=preset.head_margin,
    outline_smooth_radius=preset.outline_smooth_radius,
    min_feature_area=preset.min_feature_area,
)

st.divider()

if st.button("✨ Générer mon tampon 3D", type="primary", use_container_width=True):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg") as tmp_svg:
        tmp_svg.write(uploaded.getvalue())
        svg_path = tmp_svg.name

    try:
        with st.spinner("Création de votre tampon en cours…"):
            mesh, info = generate_stamp(
                svg_path,
                params,
                target_imprint_width_mm=stamp_width,
                relief_label=relief,
                handle_label=handle_size,
            )
        st.session_state["stamp_mesh"] = mesh
        st.session_state["stamp_info"] = info
        st.session_state["stamp_stl_bytes"] = mesh_to_stl_bytes(mesh)
    except Exception as error:
        st.error(f"Impossible de générer le tampon : {error}")
    finally:
        if os.path.exists(svg_path):
            os.remove(svg_path)

if "stamp_mesh" not in st.session_state:
    st.stop()

mesh = st.session_state["stamp_mesh"]
info = st.session_state["stamp_info"]
stl_bytes = st.session_state["stamp_stl_bytes"]

mode_display = "Motif plein" if info.stamp_mode == STAMP_MODE_FULL else "Contour"

st.subheader("Votre tampon est prêt")

st.markdown(f"**Type :** {mode_display}")
st.markdown(f"**Largeur d'empreinte :** {info.imprint_width_mm:.1f} mm")
st.markdown(f"**Hauteur totale :** {info.total_height:.1f} mm")
st.markdown(f"**Relief :** {info.relief_label} · **Poignée :** {info.handle_label}")

if info.connection_status == "OK":
    st.success("✅ Pièces connectées — prêt pour Bambu Studio")
else:
    st.warning(f"⚠️ Connexions : {info.connection_status}")

if info.watertight:
    st.success("✅ Maillage étanche")
else:
    st.warning("⚠️ Maillage à vérifier dans le slicer")

st.download_button(
    label="⬇️ Télécharger le fichier STL",
    data=stl_bytes,
    file_name="cutterlab_stamp.stl",
    mime="application/octet-stream",
    type="primary",
    use_container_width=True,
)

with st.expander("Détails techniques"):
    st.markdown(f"- Motifs : {info.feature_count}")
    st.markdown(f"- Largeur tête : {info.head_width_mm:.0f} mm")
    st.markdown(f"- Hauteur poignée : {info.handle_height:.0f} mm")
    st.markdown(f"- Hauteur transition : {info.neck_height_used:.1f} mm")
    st.markdown(f"- Hauteur relief : {info.relief_height:.1f} mm")
    st.markdown(f"- Connexions : {info.connection_status}")
    st.markdown(f"- Facteur d'échelle : {info.scale_factor:.3f}")
    for message in info.messages:
        st.caption(message)

st.subheader("Aperçu")
fig = build_preview_figure(mesh, info.imprint_frame_origin)
st.plotly_chart(fig, use_container_width=True)
st.caption(
    "Poignée en bas (plateau), face de tampon en haut. "
    "Le 0 des axes = coin du motif sur la face de contact."
)
