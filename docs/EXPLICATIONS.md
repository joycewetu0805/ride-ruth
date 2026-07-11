# Ce que nous avons fait — Audit & finalisation

Ce document explique **le projet**, **les problèmes trouvés lors de l'audit**,
**les corrections apportées** et **l'architecture finale**. Pour l'utilisation
concrète (installation, lancement, API…), voir [`MODE_D_EMPLOI.md`](MODE_D_EMPLOI.md).

---

## 1. Le projet en une phrase

Un système qui **estime le prix d'une course de transport à Kinshasa avant la
fin du trajet**, en tenant compte de l'heure, du jour, du trafic, de la demande,
de la distance, du carburant, de la météo, des événements, et en appliquant la
**TVA congolaise de 16 %**. Un modèle d'IA (Random Forest) fournit une base de
prix ; des règles métier explicites appliquent ensuite la tarification dynamique.

Pile : **Python / Flask / PostgreSQL / scikit-learn** côté serveur,
**HTML / CSS / JavaScript (Leaflet + Chart.js)** côté client,
**ESP32 + GPS NEO-6M** pour la position temps réel.

---

## 2. L'audit initial : ce qui n'allait pas

Chaque problème a été **prouvé en exécutant le code**, pas seulement en le lisant.

### 🔴 L'application ne pouvait pas démarrer
- **Aucun dossier `templates/` ni `static/`.** Flask cherchait `index.html` au
  mauvais endroit → `TemplateNotFound` sur toutes les pages. En plus, le fichier
  s'appelait `indexl.html` (faute de frappe) et les `url_for('static', …)`
  pointaient vers `static/css/` et `static/js/` qui n'existaient pas.
- **Le dashboard ne s'initialisait jamais.** `app.js` définissait toutes les
  fonctions (carte, graphique, KPIs, historique) mais **aucune n'était appelée** :
  pas de `DOMContentLoaded`, pas de rafraîchissement. La page restait vide.

### 🟠 L'« IA » n'appliquait pas la tarification annoncée
Le tarif du jeu de données ne dépendait que de `carburant + distance + trafic +
demande`. Résultat, l'heure, la météo et les événements étaient **ignorés** par
le modèle. Mesures réelles sur l'ancien `.pkl` :

| Variable   | Importance (ancien modèle) |
|------------|----------------------------|
| carburant  | **86 %**                   |
| distance   | 6,7 %                      |
| demande    | ~4 %                       |
| trafic     | ~3 %                       |
| **heure**  | **0,14 %**                 |
| **meteo**  | **0,07 %**                 |
| **evenement** | **0,04 %**              |

Démonstration (même course, on ne change que l'heure) :

```
 2h (nuit)         → 32 749 FC
17h (heure pointe) → 32 368 FC   ← le prix BAISSAIT en heure de pointe
```

La pluie ne changeait quasiment rien non plus. Le cœur même du projet ne
fonctionnait donc pas comme décrit.

### 🟡 Qualité, cohérence, déploiement
- `requirements.txt` et `README.md` étaient encodés en **UTF-16** (octets
  parasites, `pip install -r` fragilisé).
- `database.py` **imprimait le mot de passe** de la base dans les logs.
- Un bug faisait **planter le calcul de distance GPS** : `get_last_gps()` renvoie
  un dictionnaire mais le code l'indexait par des entiers (`last_gps[0]`) →
  exception systématique (500) dès qu'il y avait un point précédent.
- Un fichier SQL mort et contradictoire (`database/transport _db`), un dataset
  orphelin en double, un script de test avec mot de passe en dur, des chemins
  relatifs fragiles, une précision « 97 % » codée en dur, `debug=True` figé.

---

## 3. Les corrections apportées

### Phase 1 — Rendre l'application fonctionnelle
- Frontend réorganisé proprement :
  ```
  frontend/templates/  index.html, predict.html, admin.html
  frontend/static/css/ style.css
  frontend/static/js/  app.js
  ```
- `app.py` configure `template_folder`/`static_folder` et **ne plante plus au
  démarrage si la base est momentanément indisponible** (les pages restent servies).
- `app.js` initialise et **rafraîchit automatiquement** le dashboard (carte,
  graphique, KPIs, historique, statut serveur) ; les appels API sont **relatifs**
  → fonctionne en local comme en production sans rien changer.
- Navigation d'accueil réparée, formulaire de prédiction complété (prix carburant,
  événement).

### Phase 2 — Une vraie tarification dynamique (ML + règles)
Nous avons séparé les deux responsabilités :

1. **Le modèle** prédit un **tarif de base HT** à partir des seules
   caractéristiques de la course.
2. **`pricing.py`** applique ensuite des **coefficients métier transparents**,
   puis la **TVA 16 %**.

C'est plus explicable et contrôlable qu'un modèle « boîte noire », et surtout la
tarification dépend enfin réellement de l'heure, de la météo et des événements.

- Jeu de données régénéré : la cible `tarif_base_ht` dépend vraiment des
  caractéristiques de la course ; le **prix du carburant varie** désormais.
- L'API renvoie la **ventilation complète** : base HT → HT (après coefficients)
  → TVA → TTC.
- Bug de distance GPS corrigé (accès par clés du dictionnaire).
- Validation renforcée (trafic/demande 1–10, événement 0/1…).
- Précision affichée = **R² réel** (≈ 99 %), enregistré dans `models/metrics.json`.

### Phase 3 — Nettoyage, docs, déploiement, tests
- `requirements.txt` et `README.md` réécrits en UTF-8, README complet.
- Suppression de la fuite de mot de passe, des fichiers morts, des chemins fragiles.
- Ajout de `.env.example`, `Procfile` (gunicorn), `database/schema.sql`.
- **Suite de tests `pytest`** + **CI GitHub Actions** avec service PostgreSQL.

### Phase 4 — Contexte automatique (météo + jours fériés)
Pour supprimer les saisies manuelles et rendre le système « vivant » :

- **`weather.py`** interroge **Open-Meteo** (gratuit, sans clé) pour la météo
  actuelle à Kinshasa et la convertit en `normal` / `chaud` / `pluie`. En cas
  d'API injoignable, repli gracieux sur `normal` (jamais de blocage).
- **`holidays.py`** connaît les **jours fériés à date fixe de la RDC** et
  détermine automatiquement `evenement` (1 un jour férié, 0 sinon).
- Nouvel endpoint **`GET /context`** : renvoie l'heure et le jour locaux
  (fuseau Africa/Kinshasa), la météo temps réel et le jour férié. La page de
  prédiction propose un bouton **« Remplir le contexte automatiquement »**.

> Remarque : la logique de conversion météo et le calendrier des fériés sont
> couverts par des tests ; l'appel HTTP est simulé pour ne dépendre d'aucun
> réseau pendant les tests.

---

## 4. Architecture finale

```
                    Navigateur (pages HTML servies par Flask)
                    | fetch (URLs relatives)
                    v
        +---------------------------+
        |         Flask (app.py)    |
        |  routes pages + API (api) |
        +------------+--------------+
                     |
        +------------+-------------------------------+
        |            |                               |
        v            v                               v
   predict.py    database.py                   (ESP32 / simulateur)
   (modèle IA)   (PostgreSQL)                   -> POST /gps
        |            ^  ^
        v            |  |
   pricing.py -------+  +-- tables: predictions, gps_positions
   (règles + TVA)
```

**Flux d'une prédiction :**
`POST /predict` → validation → `predict.py` (base HT via modèle) →
`pricing.py` (coefficients + TVA) → enregistrement en base → réponse ventilée.

---

## 5. La logique de tarification en détail

`tarif_ttc = tarif_base_ht × (coef_heure × coef_jour × coef_météo × coef_événement) × 1,16`

| Facteur    | Cas                          | Coefficient |
|------------|------------------------------|-------------|
| **Heure**  | Pointe du matin (06–09 h)    | 1,35        |
|            | Pointe du soir (16–19 h)     | 1,40        |
|            | Mi-journée (12–14 h)         | 1,15        |
|            | Nuit (22–05 h)               | 1,20        |
|            | Heures creuses               | 1,00        |
| **Jour**   | Week-end (samedi/dimanche)   | 0,95        |
|            | Semaine                      | 1,00        |
| **Météo**  | Pluie                        | 1,30        |
|            | Forte chaleur                | 1,05        |
|            | Normale                      | 1,00        |
| **Événement** | Jour férié / célébration  | 1,25        |
|            | Aucun                        | 1,00        |
| **TVA**    | Toujours                     | + 16 %      |

Ces valeurs sont **regroupées et commentées dans `backend/pricing.py`** : elles
s'ajustent facilement selon vos observations de terrain à Kinshasa.

**Exemple** (course de base 11 172 FC HT, 17 h, pluie) : coefficient total
1,40 × 1,30 = 1,82 → HT 20 333 FC → TVA 3 253 FC → **TTC 23 587 FC**.

---

## 6. Le modèle IA

- **Algorithme** : `RandomForestRegressor` (scikit-learn), 300 arbres.
- **Cible** : `tarif_base_ht` (tarif de base hors taxe et hors coefficients).
- **Variables** : `distance`, `carburant`, `prix_carburant`, `trafic`,
  `demande`, `vitesse_moyenne`.
- **Performance** (jeu de test) : **R² ≈ 0,99**, MAE ≈ 560 FC (voir
  `backend/models/metrics.json`).
- **Régénérable** : `python generate_dataset.py && python train_model.py`.

> Note : le carburant reste la variable la plus « importante » car il représente
> un coût majeur et reste corrélé à la distance. C'est réaliste. Les effets
> horaires/météo/événements sont volontairement **hors du modèle**, dans les
> règles métier, pour rester explicables.

---

## 7. Base de données

Deux tables (créées automatiquement au démarrage, documentées dans
`database/schema.sql`) :

- **`predictions`** — chaque estimation, avec la ventilation
  (`tarif_base_ht`, `tarif_ht`, `tva`, `tarif` = TTC) et le contexte.
- **`gps_positions`** — positions reçues, vitesse et distance cumulée (Haversine).

---

## 8. Tests & intégration continue

- **`backend/tests/`** : suite `pytest`
  - `test_pricing.py` — règles métier (pointe > creux, pluie/événement,
    week-end, TVA 16 %, composition des coefficients).
  - `test_predict.py` — chaîne modèle + tarification.
  - `test_weather.py` — conversion météo + repli (appel HTTP simulé).
  - `test_holidays.py` — calendrier des jours fériés RDC.
  - `test_api.py` — routes Flask, validation, `/context`, et intégration
    `/predict` (si une base est disponible).
- **`.github/workflows/ci.yml`** : à chaque push / pull request, la CI installe
  les dépendances, compile le backend, **régénère le dataset et réentraîne le
  modèle** (validation du pipeline), puis lance les tests sur un PostgreSQL
  éphémère.

---

## 9. Récapitulatif des fichiers clés

| Fichier                     | Rôle                                              |
|-----------------------------|---------------------------------------------------|
| `backend/app.py`            | Application Flask (pages + API)                   |
| `backend/api.py`            | Endpoints REST                                    |
| `backend/predict.py`        | Modèle (base HT) + appel aux règles               |
| `backend/pricing.py`        | Coefficients dynamiques + TVA (règles métier)     |
| `backend/weather.py`        | Météo temps réel (Open-Meteo) → normal/chaud/pluie |
| `backend/holidays.py`       | Jours fériés RDC → `evenement` automatique        |
| `backend/database.py`       | Connexion + schéma PostgreSQL                     |
| `backend/generate_dataset.py` | Génération du jeu de données                    |
| `backend/train_model.py`    | Entraînement + métriques                          |
| `frontend/templates/*.html` | Pages (accueil, prédiction, dashboard)            |
| `frontend/static/js/app.js` | Logique client (carte, graphique, appels API)     |
| `database/schema.sql`       | Schéma de référence                               |
| `Procfile`, `.env.example`  | Déploiement et configuration                      |
