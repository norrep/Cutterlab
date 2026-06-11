# HANDOFF CUTTERLAB — Reprise propre

Tu reprends un projet Streamlit/Python appelé Cutterlab.

Objectif produit :

Créer une app très simple pour céramistes permettant de générer des outils pour l’argile :

- cutters d’emporte-pièce

- tampons pleins

- tampons contour

- futurs outils paramétriques : footring, cutter de tasse, rouleau à empreinte

Vision UX :

L’utilisateur ne doit pas avoir l’impression d’utiliser un logiciel 3D.

Il doit :

1. choisir un outil

2. importer ou créer une forme

3. voir immédiatement une preview

4. ajuster quelques paramètres simples

5. commander / exporter

Le public cible est peu technique. Éviter le vocabulaire type STL, mesh, extrusion, path, vectorisation, etc. dans l’interface.

---

## État actuel du projet

Le projet fonctionne partiellement mais souffre de dérives :

- UI trop confuse

- ordre des composants pas toujours logique

- boutons mal placés

- paramètres trop techniques

- Cursor a parfois cassé des comportements existants

- la logique tampon/cutter a été mélangée

- certaines previews ou jonctions 3D sont instables

Il faut repartir d’une base claire sans tout réécrire brutalement.

---

## Ce qu’il ne faut PAS faire

- Ne pas réinventer tout le moteur 3D si des fonctions marchent déjà.

- Ne pas changer les signatures publiques sans raison.

- Ne pas mélanger cutter et tampon dans le même flux.

- Ne pas ajouter de nouvelles features avant stabilisation.

- Ne pas créer une UI complexe.

- Ne pas exposer trop de paramètres avancés.

- Ne pas parler de téléchargement STL comme action principale.

- Ne pas casser la génération existante.

---

## Architecture souhaitée

Séparer clairement :

```txt

[app.py](http://app.py)

ui/

  [layout.py](http://layout.py)

  tool_[home.py](http://home.py)

  cutter_[page.py](http://page.py)

  stamp_[page.py](http://page.py)

  gallery_[page.py](http://page.py)

  [components.py](http://components.py)

core/

  svg_[loader.py](http://loader.py)

  image_[vectorizer.py](http://vectorizer.py)

  cutter_[engine.py](http://engine.py)

  stamp_[engine.py](http://engine.py)

  preview_[helpers.py](http://helpers.py)

  order_[system.py](http://system.py)

[config.py](http://config.py)