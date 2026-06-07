"""
Script en ligne de commande (version simple).
Pour l'interface web, lancez : streamlit run app.py
"""

from cutter_engine import CutterParams, generate_cutter, mesh_to_stl_bytes

SVG_FILE = "input.svg"
STL_FILE = "output.stl"


def main():
    print("=== Generation cutter ceramique FDM ===")

    params = CutterParams()
    mesh, info = generate_cutter(SVG_FILE, params)

    print(f"Piece principale : aire ~ {info.main_area:.1f} mm2")
    if info.island_areas:
        print(f"Pieces secondaires : {len(info.island_areas)}")
        for i, area in enumerate(info.island_areas, 1):
            print(f"  - piece {i} : aire ~ {area:.1f} mm2")

    for message in info.messages:
        print(f"  {message}")

    if info.watertight:
        print("Maillage etanche : OK")
    else:
        print("Attention : le maillage n'est pas parfaitement etanche.")

    with open(STL_FILE, "wb") as stl_file:
        stl_file.write(mesh_to_stl_bytes(mesh))

    print(f"Fichier cree : {STL_FILE}")
    print(f"  Hauteur : {info.total_height} mm")
    print("  Orientation : poignee vers le bas (pret pour Bambu Studio)")


if __name__ == "__main__":
    main()
