# Checklist MVP — Cutterlab

Checklist manuelle pour vérifier que le périmètre MVP est bien gelé avant une démo, un déploiement ou une release de test.

**Configuration attendue pour ce contrôle :**

- `config.MVP_MODE = True`
- `config.ENABLE_SHOP = False`
- `config.ENABLE_PROJECTS = False`
- `config.ENABLE_PUBLIC_STL_DOWNLOAD = False`
- `config.ENABLE_AUTO_PAYMENT = False`
- `config.ENABLE_MANUAL_ORDER_REQUEST = True`
- `config.ENABLE_COMING_SOON_TOOLS = True` *(ou `False` si les outils futurs doivent être totalement masqués)*

**Références :** `MVP_SCOPE.md`, `config.py`

---

## Navigation

- [ ] La page **Créer** est accessible depuis la barre de navigation.
- [ ] Le **Contact** est accessible (dialogue ou lien e-mail).
- [ ] **Boutique** est masquée en mode MVP (absente de la navigation).
- [ ] **Mes projets** est masqué en mode MVP (absent de la navigation).
- [ ] Tenter d’accéder manuellement à Boutique ou Mes projets redirige vers **Créer** (si applicable via session / URL interne).

---

## Outils

- [ ] **Emporte-pièce** est disponible et permet de démarrer une création.
- [ ] **Tampon** est disponible et permet de démarrer une création.
- [ ] Les outils futurs (**Rib de tournage**, **Forme de poignée**, **Footring**, **Rouleau à empreinte**, etc.) **ne sont pas sélectionnables**.
- [ ] Aucun clic sur un outil futur ne modifie l’outil sélectionné ni ne lance de génération.
- [ ] Les outils futurs sont soit **masqués** (`ENABLE_COMING_SOON_TOOLS = False`), soit affichés dans une section **« Bientôt »** avec un état visuel désactivé.

---

## Tunnel de création

### Import et validation du dessin

- [ ] Je peux **importer un SVG**.
- [ ] Je peux **importer un PNG ou JPG**.
- [ ] Je peux **valider ou corriger le dessin** (recadrage, ajustement du contour, adoucissement si photo).

### Personnalisation et preview

- [ ] Je peux modifier les **réglages simples** (taille, profondeur / relief, options essentielles de l’outil).
- [ ] Je peux voir une **preview 3D** après validation du motif.
- [ ] La preview se **met à jour** lorsque je change les réglages (actualisation de l’aperçu).

### Commande

- [ ] Je peux **envoyer une demande de commande** (formulaire prénom + e-mail, sans paiement en ligne).
- [ ] Un message de confirmation s’affiche après envoi de la demande.

---

## Restrictions MVP

- [ ] **Aucun téléchargement STL public** visible (ni « Télécharger pour imprimer », ni export STL depuis la galerie).
- [ ] **Aucun paiement automatique** (pas de Stripe, pas de « Payer maintenant »).
- [ ] **Aucun compte utilisateur** (pas de connexion, inscription ou profil).
- [ ] **Aucun projet privé simulé** accessible côté utilisateur (pas de page Mes projets active, pas de réédition depuis l’historique).
- [ ] **Aucune boutique fonctionnelle** (pas de catalogue achetable, pas de panier).

---

## Messages et promesse produit

- [ ] Le site indique clairement que les commandes sont **vérifiées manuellement** (bandeau MVP et/ou texte d’introduction).
- [ ] La promesse mentionne explicitement **emporte-pièce** et **tampon**.
- [ ] Le texte principal ne présente pas Cutterlab comme une **plateforme complète** d’outils céramique déjà disponibles.
- [ ] Les outils futurs, s’ils sont visibles, sont présentés comme **à venir** — le site ne promet pas qu’ils sont utilisables aujourd’hui.

---

## 1.2 — Parcours utilisateur simplifié

- [ ] Le parcours affiché est compréhensible sans explication externe.
- [ ] L’utilisateur comprend qu’il peut créer un emporte-pièce ou un tampon.
- [ ] L’utilisateur comprend qu’il doit importer un dessin.
- [ ] L’utilisateur comprend que le contour détecté sera utilisé pour fabriquer l’outil.
- [ ] L’utilisateur peut ajuster le dessin si le contour est mauvais.
- [ ] L’utilisateur comprend quoi vérifier dans la preview 3D.
- [ ] Le bouton final parle d’une demande de commande, pas d’un paiement automatique.
- [ ] La confirmation indique que le fichier sera vérifié manuellement.
- [ ] Aucun téléchargement STL public n’est proposé.
- [ ] Le réglage « Solidité » n’apparaît pas en mode MVP.
- [ ] Les choix « Légère / Standard / Renforcée » n’apparaissent pas comme choix de solidité en mode MVP.
- [ ] Le réglage « Poignée » n’apparaît pas en mode MVP.
- [ ] Les choix de poignée « Standard / Large » n’apparaissent pas comme choix de poignée en mode MVP.
- [ ] La génération cutter utilise toujours une valeur interne compatible avec les moteurs existants.
- [ ] La génération tampon choisit automatiquement une poignée valide.
- [ ] Le tunnel complet fonctionne : outil → import → contour → personnalisation → preview → demande.

---

## 1.3 — Téléchargement STL public

- [ ] En mode MVP, aucun bouton public « Télécharger le STL » n’est visible.
- [ ] En mode MVP, aucun bouton public « Télécharger pour imprimer » n’est visible.
- [ ] En mode MVP, aucun CTA « Télécharger » lié aux fichiers de fabrication n’est visible.
- [ ] Le CTA principal final est « Envoyer une demande de commande ».
- [ ] Le STL est toujours généré en interne.
- [ ] Une demande de commande sauvegarde toujours les fichiers nécessaires.
- [ ] L’e-mail admin contient toujours les fichiers nécessaires si SMTP est configuré.
- [ ] Le flag `ENABLE_PUBLIC_STL_DOWNLOAD` contrôle bien l’affichage public du téléchargement.
- [ ] Avec `ENABLE_PUBLIC_STL_DOWNLOAD = False`, aucun téléchargement public n’est disponible.
- [ ] Avec `ENABLE_PUBLIC_STL_DOWNLOAD = True` en local/dev, le téléchargement peut être réactivé si nécessaire.
- [ ] Aucun moteur 3D n’a été modifié.
- [ ] Le tunnel complet fonctionne encore : outil → import → contour → personnalisation → preview → demande.

---

## 1.4 — Mes projets sans authentification

- [ ] En mode MVP, « Mes projets » n’apparaît pas dans la navigation.
- [ ] En mode MVP, aucun bouton public ne renvoie vers « Mes projets ».
- [ ] En mode MVP, aucune galerie globale de projets n’est affichée.
- [ ] En mode MVP, aucun projet sauvegardé localement n’est listé publiquement.
- [ ] En mode MVP, aucun CTA « Rééditer » n’est visible.
- [ ] En mode MVP, aucun CTA de téléchargement depuis galerie n’est visible.
- [ ] Si `app_view` vaut `projects` en mode MVP, l’utilisateur est renvoyé vers Créer ou voit un message de fonctionnalité future.
- [ ] Les commandes continuent à être sauvegardées en interne.
- [ ] Les fichiers de production restent disponibles côté Cutterlab.
- [ ] Aucun système d’authentification n’a été ajouté dans cette phase.
- [ ] Aucun stockage externe n’a été ajouté dans cette phase.
- [ ] Le tunnel complet fonctionne toujours : outil → import → contour → personnalisation → preview → demande.

---

## Phase 2 — Préparer la migration sans migrer

- [ ] Le dossier core/ existe.
- [ ] Aucun fichier core/ n'importe Streamlit.
- [ ] core/pricing.py contient PriceEstimate, estimate_price et format_print_time.
- [ ] order_system.py utilise core.pricing pour le pricing.
- [ ] core/order_model.py contient les modèles métier de base.
- [ ] core/validation_service.py contient les validations simples indépendantes de l'UI.
- [ ] core/generation_service.py définit GenerationRequest, GenerationResult et generate_product.
- [ ] generate_product n'est pas encore branché à app.py.
- [ ] core/storage_service.py contient les helpers locaux de stockage.
- [ ] Le stockage actuel data/orders reste inchangé.
- [ ] scripts/check_core_no_streamlit.py existe.
- [ ] Le script check_core_no_streamlit passe.
- [ ] app.py fonctionne toujours.
- [ ] Le tunnel MVP fonctionne toujours.
- [ ] Aucune migration Next.js n'a été faite.
- [ ] Aucune API FastAPI n'a été ajoutée.
- [ ] Aucun paiement Stripe n'a été ajouté.
- [ ] Aucune authentification n'a été ajoutée.
- [ ] Aucun stockage Supabase/S3 n'a été ajouté.

---

## Phase 3 — Branchement progressif de core/

- [ ] app.py utilise validate_uploaded_file pour les uploads.
- [ ] app.py utilise validate_product_type pour sécuriser le type produit.
- [ ] app.py utilise validate_width avant génération ou commande.
- [ ] Les validations core ne changent pas le parcours normal du MVP.
- [ ] generation_service.py reste non branché à la génération réelle.
- [ ] storage_service.py ne remplace pas encore data/orders.
- [ ] Aucun moteur 3D n'a été modifié.
- [ ] app.py fonctionne toujours.
- [ ] Le tunnel MVP fonctionne toujours.
- [ ] Aucun import Streamlit n'existe dans core/.
- [ ] tests/test_core_smoke.py passe.
- [ ] scripts/check_core_no_streamlit.py passe.
- [ ] Aucune migration FastAPI n'a été faite.
- [ ] Aucune migration Next.js n'a été faite.
- [ ] Aucun stockage Supabase/S3 n'a été ajouté.
- [ ] Aucun paiement Stripe n'a été ajouté.
- [ ] Aucune authentification n'a été ajoutée.

---

## Phase 4 — Façade génération légère

- [ ] core/generation_service.py contient PreviewGenerationRequest.
- [ ] core/generation_service.py contient PreviewGenerationResult.
- [ ] PreviewGenerationResult expose des champs légers : product_type, width_mm, height_mm, price_eur, print_minutes, stl_bytes, shape_count.
- [ ] PreviewGenerationResult ne contient pas mesh.
- [ ] PreviewGenerationResult ne contient pas preview_figure.
- [ ] PreviewGenerationResult ne contient pas info.
- [ ] PreviewGenerationResult contient legacy_summary uniquement comme compatibilité temporaire Streamlit.
- [ ] legacy_summary n'est pas typé avec GenerationSummary.
- [ ] core/generation_service.py n'importe pas Streamlit.
- [ ] core/generation_service.py n'importe pas Plotly.
- [ ] core/generation_service.py n'importe pas Trimesh.
- [ ] generate_preview délègue à order_system.generate_preview_tool sans modifier les moteurs.
- [ ] app.py utilise generate_preview pour la preview.
- [ ] app.py utilise encore legacy_summary temporairement pour ne pas casser la preview.
- [ ] create_tool_order reste dans order_system.py.
- [ ] La demande de commande fonctionne toujours.
- [ ] OrderRequest et OrderRequestResult sont définis pour la suite.
- [ ] submit_order_request a été défini en Phase 4 puis branché dans app.py en Phase 5.
- [ ] Aucun moteur 3D n'a été modifié.
- [ ] scripts/check_core_no_streamlit.py passe.
- [ ] Les tests core passent.
- [ ] Le tunnel MVP fonctionne toujours.

---

## Phase 5 — Façade demande de commande

- [ ] core/generation_service.py contient OrderRequest.
- [ ] core/generation_service.py contient OrderRequestResult.
- [ ] OrderRequestResult est léger : ok, order_id, order_dir, email_sent, error, warnings.
- [ ] OrderRequestResult ne contient pas d'objet lourd.
- [ ] OrderRequestResult ne contient pas d'état Streamlit.
- [ ] core/generation_service.py contient submit_order_request.
- [ ] submit_order_request retourne un résultat structuré.
- [ ] submit_order_request délègue au flux existant sans changer le format des commandes.
- [ ] app.py utilise submit_order_request pour envoyer la demande.
- [ ] app.py continue de gérer st.session_state.
- [ ] La preview fonctionne toujours.
- [ ] La demande de commande fonctionne toujours.
- [ ] Un seul dossier commande est créé par demande.
- [ ] Aucun double e-mail n'est envoyé.
- [ ] Les fichiers de production restent disponibles en interne.
- [ ] Aucun téléchargement STL public n'est réintroduit.
- [ ] Aucun paiement en ligne n'est ajouté.
- [ ] Aucun compte utilisateur n'est ajouté.
- [ ] Aucun paiement Stripe n'est ajouté.
- [ ] Aucun stockage Supabase/S3 n'est ajouté.
- [ ] Aucun moteur 3D n'a été modifié.
- [ ] core/ n'importe pas Streamlit.
- [ ] scripts/check_core_no_streamlit.py passe.
- [ ] tests/test_core_smoke.py passe.
- [ ] Le tunnel MVP complet fonctionne toujours.

---

## Phase 6 — Stabilisation finale MVP

- [ ] app.py utilise core.generation_service.generate_preview.
- [ ] app.py utilise core.generation_service.submit_order_request.
- [ ] app.py continue de gérer st.session_state.
- [ ] core/ ne contient aucun import Streamlit.
- [ ] core/generation_service.py ne contient pas d'import Plotly.
- [ ] core/generation_service.py ne contient pas d'import Trimesh.
- [ ] PreviewGenerationResult reste léger.
- [ ] OrderRequestResult reste léger.
- [ ] legacy_summary reste temporaire pour compatibilité Streamlit.
- [ ] MVP_MODE est actif.
- [ ] Boutique désactivée.
- [ ] Mes projets désactivé.
- [ ] Téléchargement STL public désactivé.
- [ ] Solidité masquée en MVP.
- [ ] Poignée masquée en MVP.
- [ ] Le tunnel emporte-pièce fonctionne.
- [ ] Le tunnel tampon fonctionne.
- [ ] La demande de commande crée un seul dossier.
- [ ] data/orders/order_* est ignoré par Git.
- [ ] Les commandes générées ne sont pas trackées.
- [ ] scripts/check_core_no_streamlit.py passe.
- [ ] tests/test_core_smoke.py passe.
- [ ] tests/test_internal_production_smoke.py passe.
- [ ] README.md reflète l'état actuel.

---

## Phase 8 — Nettoyage contrôlé app.py

- [ ] Les imports inutilisés évidents ont été retirés.
- [ ] Les anciennes références directes obsolètes à la génération ont été retirées.
- [ ] app.py utilise toujours core.generation_service.generate_preview.
- [ ] app.py utilise toujours core.generation_service.submit_order_request.
- [ ] app.py continue de gérer st.session_state.
- [ ] Les clés session_state ont été vérifiées.
- [ ] Aucune clé session_state importante n'a été renommée.
- [ ] Les clés customer_prenom / order_email_msg sont conservées temporairement même si peu utilisées.
- [ ] Les fonctions mortes non critiques sont conservées si leur suppression présente un risque.
- [ ] Aucun moteur 3D n'a été modifié.
- [ ] L'UX visible n'a pas changé.
- [ ] Boutique reste désactivée.
- [ ] Mes projets reste désactivé.
- [ ] Téléchargement STL public reste désactivé.
- [ ] Solidité et Poignée restent masquées en MVP.
- [ ] Le tunnel emporte-pièce fonctionne.
- [ ] Le tunnel tampon fonctionne.
- [ ] La demande de commande fonctionne.
- [ ] Les tests essentiels passent.

---

## Phase 9 — Préparation API future

- [ ] PreviewGenerationResult expose to_api_dict().
- [ ] PreviewGenerationResult.to_api_dict n'expose pas legacy_summary.
- [ ] PreviewGenerationResult.to_api_dict n'expose pas stl_bytes directement.
- [ ] PreviewGenerationResult.to_api_dict expose has_stl.
- [ ] PreviewGenerationResult.to_api_dict n'expose pas mesh.
- [ ] PreviewGenerationResult.to_api_dict n'expose pas preview_figure.
- [ ] PreviewGenerationResult.to_api_dict n'expose pas info.
- [ ] OrderRequestResult expose to_api_dict().
- [ ] OrderRequestResult.to_api_dict reste léger.
- [ ] OrderRequestResult.to_api_dict est JSON-sérialisable.
- [ ] Les modèles métier simples sont sérialisables si applicable.
- [ ] legacy_summary reste temporaire pour app.py.
- [ ] Aucune API FastAPI n'a été ajoutée.
- [ ] Aucune migration Next.js n'a été faite.
- [ ] Aucun stockage Supabase/S3 n'a été ajouté.
- [ ] Aucun paiement Stripe n'a été ajouté.
- [ ] Aucun moteur 3D n'a été modifié.
- [ ] API_READY_NOTES.md existe.
- [ ] Le MVP Streamlit fonctionne toujours.

---

## Décision Phase 10 — Option A

- [ ] Le MVP reste en Streamlit pour la bêta.
- [ ] Aucune migration FastAPI / Next.js n'est lancée maintenant.
- [ ] L'objectif court terme est de tester le tunnel avec de vrais utilisateurs.
- [ ] Le tunnel public reste : import fichier → preview 3D → demande de commande.
- [ ] Les fichiers de production restent internes.
- [ ] Le téléchargement STL public reste désactivé.
- [ ] Le paiement en ligne reste désactivé.
- [ ] Les comptes utilisateurs restent désactivés.
- [ ] La future migration reste préparée mais non déclenchée.

---

## Contrôle de non-régression (optionnel)

Après avoir passé `MVP_MODE = False` et réactivé les flags concernés :

- [ ] La navigation complète réapparaît (Boutique, Mes projets) si les flags correspondants sont à `True`.
- [ ] Le téléchargement STL réapparaît si `ENABLE_PUBLIC_STL_DOWNLOAD = True`.
- [ ] Le parcours de création emporte-pièce / tampon fonctionne toujours.

---

## Notes de session

| Date | Testeur | Version / branche | Résultat | Commentaires |
|------|---------|-------------------|----------|--------------|
|      |         |                   | ☐ OK ☐ KO |              |

---

*Dernière rédaction : checklist MVP — tunnel création + commande manuelle, emporte-pièce et tampon uniquement ; sections 1.2 parcours utilisateur simplifié, 1.3 téléchargement STL public, 1.4 Mes projets sans authentification, Phase 2 préparation migration, Phase 3 branchement progressif de core/, Phase 4 façade génération légère, Phase 5 façade demande de commande, Phase 6 stabilisation finale MVP, Phase 8 nettoyage contrôlé app.py, Phase 9 préparation API future, Décision Phase 10 option A.*
