# Cutterlab

> **Vos dessins. Nos outils.**

Transformez un dessin ou une photo en outil personnalisé — emporte-pièce, tampon, et bientôt bien plus. Cutterlab cache toute la complexité technique : vous décrivez votre besoin, nous fabriquons l'outil.

📖 **[Vision produit](./VISION.md)** — pourquoi Cutterlab existe (lecture recommandée en premier)

---

## État du projet

| Composant | Statut |
|-----------|--------|
| Moteurs Python (cutter, stamp, vectorisation) | ✅ Production (prototype Streamlit) |
| **V2 Web** (Next.js + FastAPI) | 🚧 En développement — branche `next-frontend-migration` |
| Détail avancement | [PROJECT_STATUS.md](./PROJECT_STATUS.md) |

---

## Architecture (V2)

Monorepo **apps/** + **packages/** :

```txt
apps/
  web/          Next.js — Home, Atelier, Gallery
  api/          FastAPI — HTTP, orchestration
  worker/       Jobs génération & vectorisation

packages/
  domain/       Entités métier
  engines/      ToolEngine Registry + ToolDefinition
  storage/      BlobStore, repositories
  sdk/          Client TypeScript (OpenAPI)

legacy/
  streamlit/    Prototype interne (app.py historique)
```

**Stack** : Next.js · TypeScript · Tailwind · React Three Fiber · FastAPI · PostgreSQL · Redis · Python (trimesh, OpenCV, Shapely)

Schéma détaillé → [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md)

---

## Prérequis

### Prototype Streamlit (actuel)

- Python **3.10+**
- Windows, macOS ou Linux

### V2 (en cours)

- Node.js **20+**
- Python **3.10+**
- Docker & Docker Compose (PostgreSQL, Redis)
- Git

---

## Démarrage rapide — Streamlit (prototype interne)

Le prototype Streamlit reste disponible pour validation moteur et usage interne.

```powershell
cd Cutterlab
python -m venv venv
venv\Scripts\activate          # macOS/Linux : source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Ouvrir http://localhost:8501

### Tests moteur & core

```powershell
python scripts/check_core_no_streamlit.py
python -m pytest tests/test_core_smoke.py tests/test_ux_smoke.py tests/test_internal_production_smoke.py -q
```

---

## Démarrage rapide — V2 Web

**Branche :** `next-frontend-migration`

```powershell
cd apps/web
npm install
npm run dev          # http://localhost:3000
```

Autres commandes :

```powershell
npm run build        # build production
npm run lint         # ESLint
npm run format:check # Prettier
```

Routes placeholder Sprint 1 : `/`, `/workshop`, `/gallery`, `/shop`

### API & Worker (Sprint 6+)

```powershell
# À venir — apps/api, docker compose, apps/worker
```

---

## Structure du repository

```txt
Cutterlab/
├── VISION.md                 Pourquoi Cutterlab existe
├── ROADMAP.md                Sprints de développement
├── CONTRIBUTING.md           Règles de contribution
├── PROJECT_STATUS.md         Tableau de bord
├── README.md                 Ce fichier
│
├── apps/
│   ├── web/                  Frontend Next.js
│   ├── api/                  Backend FastAPI
│   └── worker/               Worker jobs async
│
├── packages/
│   ├── domain/
│   ├── engines/
│   ├── storage/
│   ├── config/
│   ├── types/
│   └── sdk/
│
├── legacy/                   Streamlit (app.py, ui_theme.py)
│
├── docs/
│   ├── ARCHITECTURE.md       Synthèse architecture V2
│   └── adr/                  Architecture Decision Records
│
├── cutter_engine.py          Moteur emporte-pièce
├── stamp_engine.py           Moteur tampon
├── image_vectorizer.py       Vectorisation images
├── order_system.py           Orchestration commandes (legacy)
├── core/                     Façade API-ready (migration → packages/)
├── config.py                 Feature flags & constantes
├── presets.py                Presets métier
├── data/                     Commandes & projets locaux (gitignored)
└── tests/
```

---

## Commandes principales

| Commande | Description |
|----------|-------------|
| `streamlit run app.py` | Prototype Streamlit |
| `npm run dev` (apps/web) | Frontend V2 dev |
| `uvicorn main:app --reload` (apps/api) | API V2 dev |
| `pytest tests/` | Tests Python |
| `python scripts/check_core_no_streamlit.py` | Vérif isolation core |

---

## Documentation

| Document | Audience | Contenu |
|----------|----------|---------|
| [VISION.md](./VISION.md) | Tous | Mission, philosophie, règles produit |
| [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md) | Développeurs | Briques système, flux, entités |
| [docs/adr/](./docs/adr/) | Développeurs | Décisions architecture (ADR-001…) |
| [ROADMAP.md](./ROADMAP.md) | Équipe | Sprints & livrables |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | Contributeurs | Conventions & workflow |
| [PROJECT_STATUS.md](./PROJECT_STATUS.md) | Équipe | Avancement quotidien |

---

## MVP Streamlit — rappel

Le tunnel public actuel (Streamlit) : **import → preview 3D → demande de commande**. Pas de compte, pas de paiement en ligne, pas de téléchargement STL public. Fichiers production dans `data/orders/`.

La V2 remplace progressivement l'interface publique ; les moteurs Python sont **conservés**.

---

## Licence & contact

*(À compléter.)*

---

*Cutterlab — Vos dessins. Nos outils.*
