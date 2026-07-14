# Architecture Decision Records

Index des décisions d'architecture Cutterlab. Le contenu complet de chaque ADR a été validé en phase conception (constitution technique v1.0).

**Statut global** : ✅ validés — fichiers individuels à matérialiser au fil des besoins ; l'index ci-dessous fait foi.

---

| ID | Titre | Statut |
|----|-------|--------|
| ADR-001 | Pourquoi Next.js pour le frontend | Accepté |
| ADR-002 | Pourquoi FastAPI pour le backend | Accepté |
| ADR-003 | Pourquoi conserver le moteur Python existant | Accepté |
| ADR-004 | Pourquoi adopter un monorepo apps/packages | Accepté |
| ADR-005 | Pourquoi séparer WorkshopSession, Creation et ToolDesign | Accepté |
| ADR-006 | Pourquoi PostgreSQL comme base principale | Accepté |
| ADR-007 | Pourquoi les fichiers générés deviennent des Assets | Accepté |
| ADR-008 | Pourquoi un ToolEngine Registry | Accepté |
| ADR-009 | Pourquoi cacher la complexité technique | Accepté |
| ADR-010 | Pourquoi Atelier et non Configurateur | Accepté |
| ADR-011 | Pourquoi frontend mocké avant le moteur | Accepté |
| ADR-012 | Pourquoi conserver Streamlit pendant la migration | Accepté |
| ADR-013 | Pourquoi jobs async pour les générations | Accepté |
| ADR-014 | Pourquoi le prix apparaît une seule fois | Accepté |
| ADR-015 | Pourquoi décrire son besoin plutôt que régler des paramètres | Accepté |
| ADR-016 | ToolDefinition comme couche déclarative du Registry | Accepté |
| ADR-017 | Preview Asset GLB pour le web, STL pour la fabrication | Accepté — [017-preview-asset-glb-web.md](./017-preview-asset-glb-web.md) |
| ADR-018 | PreviewAsset entité domaine et cameraHints moteur | Accepté — [018-preview-asset-entity-camerahints.md](./018-preview-asset-entity-camerahints.md) |
| ADR-019 | Living Workshop Pipeline — architecture 3 niveaux | Proposé — [019-living-workshop-pipeline.md](./019-living-workshop-pipeline.md) |
| ADR-020 | ToolDesign Entity — source de vérité Atelier | Proposé — [020-tool-design-entity.md](./020-tool-design-entity.md) |
| ADR-021 | Drawing Interpretation Engine — compréhension du dessin | Accepté — [021-drawing-interpretation-engine.md](./021-drawing-interpretation-engine.md) |
| ADR-022 | Live Preview Layer — feedback immédiat Atelier | Proposé — [022-live-preview-layer.md](./022-live-preview-layer.md) |
| ADR-023 | Material Intelligence — matière, pas métier | Accepté — [023-material-intelligence-engine.md](./023-material-intelligence-engine.md) |
| ADR-024 | Unified CutterParams Resolution — patches vs bridges | Proposé — [024-unified-cutterparams-resolution.md](./024-unified-cutterparams-resolution.md) |
| ADR-025 | Contours intérieurs — politique MVP cutter (inactifs par défaut) | Accepté — [025-inner-contour-default-policy.md](./025-inner-contour-default-policy.md) |

Pour matérialiser un ADR : créer `docs/adr/NNN-titre-court.md` selon le format défini dans [CONTRIBUTING.md](../../CONTRIBUTING.md).

Numéro suivant pour une nouvelle décision : **ADR-026**

---

## Documents liés

- [ARCHITECTURE.md](../ARCHITECTURE.md) — synthèse
- [VISION.md](../../VISION.md) — vision produit
