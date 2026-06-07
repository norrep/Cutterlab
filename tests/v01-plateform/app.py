"""
Application web Cutterlab (Streamlit).
Interface simple type Canva/Cricut — la geometrie est dans cutter_engine.py.
"""

import os
import tempfile

import plotly.graph_objects as go
import streamlit as st

from cutter_engine import (
    CutterParams,
    build_params_from_simple,
    generate_cutter,
    mesh_to_stl_bytes,
    simplify_mesh_for_preview,
)


# ---------------------------------------------------------------------------
# Mise en page
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Cutterlab",
    page_icon="✂️",
    layout="centered",
)

st.title("Cutterlab")
st.markdown(
    "Créez votre **emporte-pièce** en 3D en quelques clics. "
    "Chargez un SVG, réglez la taille, téléchargez le fichier pour votre imprimante."
)


# ---------------------------------------------------------------------------
# 1. Fichier SVG
# ---------------------------------------------------------------------------

uploaded = st.file_uploader(
    "Votre dessin (fichier SVG)",
    type=["svg"],
    help="Tracez votre forme dans Illustrator, Inkscape ou Canva, "
    "puis exportez en SVG avec des contours fermés.",
)

if uploaded is None:
    st.info("👆 Commencez par déposer votre fichier SVG.")
    st.stop()


# ---------------------------------------------------------------------------
# 2. Réglages simples
# ---------------------------------------------------------------------------

st.subheader("Réglages")

# A. Largeur de découpe
cutting_width = st.number_input(
    "Largeur du cutter (mm)",
    min_value=10.0,
    max_value=300.0,
    value=80.0,
    step=1.0,
    help="Largeur utile de découpe, **sans** la poignée extérieure. "
    "Votre SVG sera redimensionné automatiquement.",
)

# B. Profondeur + C. Solidité côte à côte
col_depth, col_solid = st.columns(2)

with col_depth:
    depth = st.selectbox(
        "Profondeur",
        options=["Faible", "Standard", "Profonde"],
        index=1,
        help="Hauteur de la zone qui coupe l'argile.",
    )

with col_solid:
    solidity = st.selectbox(
        "Solidité",
        options=["Fine", "Standard", "Renforcée"],
        index=1,
        help="Épaisseur de la paroi et de la poignée.",
    )

# D. Détails fins
fine_details = st.toggle(
    "Détails fins",
    value=False,
    help="Active une meilleure qualité des courbes (recommandé pour les petits détails).",
)


# ---------------------------------------------------------------------------
# Presets internes → paramètres techniques de base
# ---------------------------------------------------------------------------

preset = build_params_from_simple(depth, solidity, fine_details)


# ---------------------------------------------------------------------------
# Paramètres avancés (masqués)
# ---------------------------------------------------------------------------

with st.expander("Paramètres avancés"):
    st.caption(
        "Réservé aux utilisateurs expérimentés. "
        "Les valeurs ci-dessous remplacent les réglages automatiques."
    )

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
        "Hauteur renforts dans la lame (mm)", 2.0, 12.0,
        preset.rib_extend_below, 0.5,
    )
    adv_samples = st.slider(
        "Qualité des courbes", 50, 500, preset.samples, 10,
    )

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


# ---------------------------------------------------------------------------
# 3. Génération
# ---------------------------------------------------------------------------

st.divider()

if st.button("✨ Générer mon fichier 3D", type="primary", use_container_width=True):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".svg") as tmp_svg:
        tmp_svg.write(uploaded.getvalue())
        svg_path = tmp_svg.name

    try:
        with st.spinner("Création de votre pièce en cours…"):
            mesh, info = generate_cutter(
                svg_path,
                params,
                target_cutting_width_mm=cutting_width,
                depth_label=depth,
                solidity_label=solidity,
            )

        st.session_state["mesh"] = mesh
        st.session_state["info"] = info
        st.session_state["stl_bytes"] = mesh_to_stl_bytes(mesh)

    except Exception as error:
        st.error(f"Impossible de générer le fichier : {error}")

    finally:
        if os.path.exists(svg_path):
            os.remove(svg_path)


# ---------------------------------------------------------------------------
# 4. Résultat
# ---------------------------------------------------------------------------

if "mesh" not in st.session_state:
    st.stop()

mesh = st.session_state["mesh"]
info = st.session_state["info"]
stl_bytes = st.session_state["stl_bytes"]

st.subheader("Votre pièce est prête")

# Résumé simple
st.markdown(f"**Largeur de découpe :** {info.cutting_width_mm:.1f} mm")
st.markdown(f"**Hauteur totale :** {info.total_height:.0f} mm")
st.markdown(f"**Solidité :** {info.solidity}")

if info.watertight:
    st.success("✅ Fichier 3D valide — prêt pour Bambu Studio")
else:
    st.warning("⚠️ Fichier 3D à vérifier dans votre slicer avant impression")

st.download_button(
    label="⬇️ Télécharger le fichier STL",
    data=stl_bytes,
    file_name="cutterlab.stl",
    mime="application/octet-stream",
    type="primary",
    use_container_width=True,
)

# Détails techniques (masqués)
with st.expander("Détails techniques"):
    st.markdown(f"- Profondeur : {info.depth}")
    st.markdown(f"- Facteur d'échelle : {info.scale_factor:.3f}")
    st.markdown(f"- Aire principale : {info.main_area:.0f} mm²")
    if info.island_areas:
        st.markdown(f"- Pièces secondaires : {len(info.island_areas)}")
    st.markdown(
        f"- Renforts : {info.main_ribs_count} | "
        f"Ponts de liaison : {info.bridge_ribs_count}"
    )
    for message in info.messages:
        st.caption(message)

# Aperçu 3D
st.subheader("Aperçu")
preview = simplify_mesh_for_preview(mesh)

fig = go.Figure(
    data=[
        go.Mesh3d(
            x=preview.vertices[:, 0],
            y=preview.vertices[:, 1],
            z=preview.vertices[:, 2],
            i=preview.faces[:, 0],
            j=preview.faces[:, 1],
            k=preview.faces[:, 2],
            color="#7EC8E3",
            opacity=1.0,
            flatshading=True,
        )
    ]
)
fig.update_layout(
    scene=dict(aspectmode="data"),
    margin=dict(l=0, r=0, t=0, b=0),
    height=420,
)
st.plotly_chart(fig, use_container_width=True)
st.caption("La poignée est orientée vers le bas : posez le fichier tel quel sur le plateau.")
