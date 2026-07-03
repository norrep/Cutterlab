# Statut du projet Cutterlab

Tableau de bord — mettre à jour à la clôture de chaque sprint.

---

## Phase de conception

| Élément | Statut |
|---------|--------|
| Vision | ✅ Figée — [VISION.md](./VISION.md) |
| UX Home | ✅ Validée |
| UX Atelier | ✅ Validée |
| Architecture | ✅ Figée — [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) |
| ADR | ✅ Rédigés — [docs/adr/](./docs/adr/) |
| Documentation fondatrice | ✅ Rédigée |

**Phase de conception : terminée.**  
Le développement se poursuit exclusivement par sprints → [ROADMAP.md](./ROADMAP.md)

---

## Stack validée

| Couche | Technologie |
|--------|-------------|
| Frontend | Next.js, TypeScript, Tailwind, React Three Fiber |
| Backend | FastAPI, Pydantic, OpenAPI `/api/v1` |
| Worker | Python, Redis queue |
| Base de données | PostgreSQL |
| Fichiers | BlobStore (local → S3) |
| Moteurs | Python existant (ToolEngine Registry) |
| Preview V1 | STL simplifié + R3F |
| Prototype interne | Streamlit (legacy) |

---

## Branche de travail V2

`next-frontend-migration` — ✅ créée

---

## Développement

### Phase 1 — Frontend mocké

- [x] **Sprint 1** — Initialisation du monorepo
- [x] **Sprint 2** — Home
- [x] **Sprint 3** — Atelier (layout & panneaux)
- [x] **Sprint 4** — Preview 3D product rendering (R3F studio, STL Python, interactions, cadrage silhouette)
- [ ] **Sprint 5** — Gallery & finition Phase 1 — *prochain*

### Phase 2 — API & persistance

- [ ] **Sprint 6** — API foundation (FastAPI, PostgreSQL, CRUD)
- [ ] **Sprint 7** — Upload & Assets
- [ ] **Sprint 8** — Jobs & Worker scaffold

### Phase 3 — Moteur & fabrication

- [ ] **Sprint 9** — ToolDefinition & Registry
- [ ] **Sprint 10** — Vectorisation & analyse
- [ ] **Sprint 11** — Génération & Preview 3D réelle
- [ ] **Sprint 12** — Commande

### Phase 4 — Consolidation

- [ ] **Sprint 13** — Modifier le dessin (crop)
- [ ] **Sprint 14** — Autosave serveur & reprise session
- [ ] **Sprint 15** — Tests, observabilité, durcissement beta

---

## Backlog post-MVP (non démarré)

- [ ] Gallery publique & publication Creation
- [ ] Comptes utilisateur & bibliothèque
- [ ] Outils additionnels (rouleau, rib, profil, poignée)
- [ ] IA génération / édition dessin
- [ ] Marketplace & abonnement premium
- [ ] Mode pro (Organizations)
- [ ] apps/admin (remplacement Streamlit)
- [ ] Application mobile
- [ ] Partenaires fabrication

---

## Dernière mise à jour

Sprint 4 validé — visualisation produit Atelier (studio PLA, cadrage silhouette, interactions fluides, palette Home). Prochain : Sprint 5 (Gallery & finition Phase 1).

---

*Voir [ROADMAP.md](./ROADMAP.md) pour le détail de chaque sprint.*
