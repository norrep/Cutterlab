# Cutterlab Architecture

## Goal

Keep the project modular and understandable.

## Desired structure

```txt
app.py

ui/
  home.py
  cutter_page.py
  stamp_page.py
  gallery_page.py
  components.py
  layout.py

core/
  cutter_engine.py
  stamp_engine.py
  svg_loader.py
  image_vectorizer.py
  preview_helpers.py
  export_system.py

docs/

```

## Rules

- UI logic must stay inside /ui
- Geometry logic must stay inside /core
- No geometry code in Streamlit layout files
- No giant [app.py](http://app.py)
- Reusable components only

## Priority

1. stabilize geometry
2. stabilize UX
3. simplify flows
4. prepare ecommerce

