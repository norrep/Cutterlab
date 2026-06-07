"""

Application web Cutterlab (Streamlit).

Interface simple type Canva/Cricut — la geometrie est dans cutter_engine.py.

"""



import os

import tempfile

from io import BytesIO



import streamlit as st

from PIL import Image

from streamlit_cropper import st_cropper



from cutter_engine import (

    CutterParams,

    build_params_from_simple,

    build_preview_figure,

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

    "Importez un **SVG** ou une **photo de croquis**, réglez la taille, "

    "téléchargez le fichier pour votre imprimante."

)





# ---------------------------------------------------------------------------

# 1. Source : SVG ou image

# ---------------------------------------------------------------------------



source_mode = st.radio(

    "Comment voulez-vous importer votre motif ?",

    options=["Fichier SVG", "Image PNG / JPG"],

    horizontal=True,

)



uploaded_svg = None

uploaded_image = None

use_image_workflow = source_mode == "Image PNG / JPG"



if use_image_workflow:

    uploaded_image = st.file_uploader(

        "Votre image (PNG, JPG, JPEG)",

        type=["png", "jpg", "jpeg"],

        help="Photo de croquis, dessin scanné ou image trouvée sur internet. "

        "Idéal : trait noir sur fond blanc.",

    )

    if uploaded_image is None:

        st.info("👆 Commencez par déposer votre image.")

        st.stop()

else:

    uploaded_svg = st.file_uploader(

        "Votre dessin (fichier SVG)",

        type=["svg"],

        help="Tracez votre forme dans Illustrator, Inkscape ou Canva, "

        "puis exportez en SVG avec des contours fermés.",

    )

    if uploaded_svg is None:

        st.info("👆 Commencez par déposer votre fichier SVG.")

        st.stop()





# ---------------------------------------------------------------------------

# 1b. Workflow image : recadrage visuel, prétraitement, validation

# ---------------------------------------------------------------------------



if use_image_workflow:

    image_bytes = uploaded_image.getvalue()

    image_key = f"{uploaded_image.name}_{len(image_bytes)}"



    if st.session_state.get("image_key") != image_key:

        st.session_state.image_key = image_key

        st.session_state.image_contour_validated = False

        st.session_state.validated_svg_text = None



    st.subheader("Préparer l'image")



    pil_source = Image.open(BytesIO(image_bytes)).convert("RGB")



    st.markdown(

        "**Recadrez visuellement** — déplacez et redimensionnez le cadre vert "

        "pour entourer uniquement votre dessin (pas toute la photo)."

    )

    cropped_pil = st_cropper(

        pil_source,

        realtime_update=True,

        aspect_ratio=None,

        box_color="#00C853",

        return_type="image",

    )



    st.subheader("Réglages du trait")



    col_pre1, col_pre2 = st.columns(2)

    with col_pre1:

        use_otsu = st.checkbox(

            "Détection automatique du trait",

            value=True,

            help="Recommandé pour les photos. Décochez pour régler le seuil à la main.",

        )

        threshold = st.slider(

            "Détection du trait",

            0,

            255,

            128,

            1,

            disabled=use_otsu,

            help="Plus la valeur est basse, plus les zones sombres sont détectées.",

        )

        invert = st.checkbox(

            "Inverser noir / blanc",

            value=False,

            help="Cochez si votre dessin est blanc sur fond noir.",

        )

    with col_pre2:

        auto_trim = st.checkbox(

            "Rogner les marges blanches",

            value=True,

            help="Ignore automatiquement le vide autour du croquis.",

        )

        denoise = st.slider(

            "Nettoyer les petits défauts",

            0,

            8,

            2,

            1,

            help="Enlève les petits points parasites.",

        )

        smooth = st.slider(

            "Lisser le contour",

            0,

            8,

            3,

            1,

            help="Adoucit le trait détecté et compense la simplification "

            "(plus de points, courbe plus fidèle).",

        )



    simplify = st.slider(

        "Simplification du contour",

        0.2,

        8.0,

        1.0,

        0.2,

        help="Réduit les micro-détails. Le lissage réinjecte des points pour "

        "éviter les formes trop anguleuses.",

    )



    settings = VectorizeSettings(

        threshold=threshold,

        use_otsu=use_otsu,

        invert=invert,

        denoise=denoise,

        smooth=smooth,

        simplify=simplify,

        auto_trim=auto_trim,

    )



    vector_error = None

    vector_result = None

    try:

        cropped_bgr = pil_to_bgr(cropped_pil)

        vector_result = vectorize_cropped_image(cropped_bgr, settings)

    except Exception as error:

        vector_error = str(error)



    if vector_error:

        st.error(f"Impossible de vectoriser l'image : {vector_error}")

        st.caption(

            "Conseils : recadrez plus serré autour du dessin, activez l'inversion, "

            "ou désactivez la détection automatique pour ajuster le seuil."

        )

        st.stop()



    st.markdown("**Validez le contour** — comparez le dessin et la forme vectorisée.")

    col_draw, col_contour = st.columns(2)

    with col_draw:

        st.caption("Votre dessin")

        st.image(bgr_to_rgb(vector_result.cropped_bgr), use_container_width=True)

    with col_contour:

        st.caption("Contour vectorisé (points en rouge)")

        st.image(
            bgr_to_rgb(vector_result.preview_contour_bgr),
            use_container_width=True,
        )

    with st.expander("Aperçus techniques", expanded=False):

        col_bw, col_overlay = st.columns(2)

        with col_bw:

            st.caption("Noir & blanc")

            st.image(vector_result.binary, clamp=True, use_container_width=True)

        with col_overlay:

            st.caption("Superposition (fond atténué)")

            st.image(
                bgr_to_rgb(vector_result.preview_comparison_bgr),
                use_container_width=True,
            )



    st.caption(

        f"Contour : ~{vector_result.contour_area_px:.0f} px² · "

        f"{vector_result.point_count} points"

    )



    if st.button("✅ Valider ce contour", type="primary", use_container_width=True):

        st.session_state.validated_svg_text = polygons_to_svg(

            [vector_result.main_polygon]

        )

        st.session_state.image_contour_validated = True

        st.session_state.pop("mesh", None)

        st.success("Contour validé. Vous pouvez maintenant générer le fichier 3D.")



    if not st.session_state.get("image_contour_validated"):

        st.warning(

            "Comparez les deux images côte à côte : le contour magenta doit épouser "

            "votre dessin. Cliquez sur **Valider ce contour** si c'est bon."

        )

        st.stop()



    st.success("Contour image validé — réglages du cutter ci-dessous.")





# ---------------------------------------------------------------------------

# 2. Réglages cutter (commun SVG et image)

# ---------------------------------------------------------------------------



st.subheader("Réglages")



cutting_width = st.number_input(

    "Largeur du cutter (mm)",

    min_value=10.0,

    max_value=300.0,

    value=80.0,

    step=1.0,

    help="Largeur utile de découpe, **sans** la poignée extérieure. "

    "Votre motif sera redimensionné automatiquement.",

)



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



fine_details = st.toggle(

    "Détails fins",

    value=False,

    help="Active une meilleure qualité des courbes (recommandé pour les petits détails).",

)



preset = build_params_from_simple(depth, solidity, fine_details)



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

        "Hauteur renforts dans la lame (mm)",

        2.0,

        12.0,

        preset.rib_extend_below,

        0.5,

    )

    adv_samples = st.slider(

        "Qualité des courbes",

        50,

        500,

        preset.samples,

        10,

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

    if use_image_workflow and not st.session_state.get("image_contour_validated"):

        st.error("Validez d'abord le contour de l'image.")

    else:

        if use_image_workflow:

            svg_content = st.session_state.get("validated_svg_text", "")

            with tempfile.NamedTemporaryFile(

                delete=False, suffix=".svg", mode="w", encoding="utf-8"

            ) as tmp_svg:

                tmp_svg.write(svg_content)

                svg_path = tmp_svg.name

        else:

            with tempfile.NamedTemporaryFile(delete=False, suffix=".svg") as tmp_svg:

                tmp_svg.write(uploaded_svg.getvalue())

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



st.subheader("Aperçu")

fig = build_preview_figure(mesh, info.cutting_frame_origin)

st.plotly_chart(fig, use_container_width=True)

st.caption(

    f"Zone de coupe : {info.cutting_size_mm[0]:.0f} × {info.cutting_size_mm[1]:.0f} × "

    f"{info.cutting_size_mm[2]:.0f} mm — le 0 de chaque axe correspond au coin de cette zone "

    "(ligne rouge). Poignée vers le bas, fichier prêt pour le plateau."

)


