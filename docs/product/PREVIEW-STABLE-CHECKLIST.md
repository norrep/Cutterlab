# Preview Stable — Checklist

> Valider que la base Preview V2.2 est durable avant les prochains sprints.

---

## 1. Pipeline unique

- [x] Dev Atelier utilise `production_mesh_static`
- [x] Un seul nœud GLB `product`
- [x] `isProductionMeshStaticPipeline()` route branche statique
- [x] STL non émis en `workshop_fast`
- [ ] Bascule prod publique (planned)

## 2. Géométrie gelée

- [x] `assemble_cutter()` non modifié
- [x] Export GLB production static inchangé
- [x] Normalisation viewer — transforms only
- [ ] Parité STL/GLB sur 6 motifs fixtures

## 3. Hero V2.2

- [x] `positionY` + `rotation` + `functionalBand` seulement
- [x] Pas de float / oscillation / squash
- [x] Référence statique par défaut
- [x] Reveal dev-gated
- [ ] Validation visuelle 6 formes
- [ ] Captures jump_cut · apex · hold · orbit_handoff

## 4. Tests

- [x] Tests TS Hero (5 fichiers)
- [x] Contrat Python dev-gated mis à jour
- [ ] CI integration workshop vert

## 5. Documentation

- [x] PREVIEW-README.md
- [x] PREVIEW-ARCHITECTURE.md
- [x] PREVIEW-V2.2-PRODUCT-PRESENTATION-ARC.md (tmp)

## 6. Code mort nettoyé

- [x] `computeLevitationLiftZ` retiré
- [x] `compute-camera-facing-hero-rotation` retiré (sprint précédent)
- [x] Float / squash / courbes organiques retirés
- [ ] Legacy `multi_region` — après bascule prod

## 7. Validation manuelle

| Forme | OK |
|-------|-----|
| Petite étoile | ☐ |
| Étoile 80 mm | ☐ |
| Étoile 150 mm | ☐ |
| Cœur | ☐ |
| Allongé | ☐ |
| Concave | ☐ |
