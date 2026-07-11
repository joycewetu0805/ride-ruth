# Ride Ruth — Tarification dynamique du transport à Kinshasa

Système intelligent d'estimation du prix d'une course **avant la fin du trajet**,
adapté aux réalités de Kinshasa. Le prix est calculé en deux temps :

1. **Modèle IA (Random Forest)** — estime un *tarif de base hors taxe* à partir
   des caractéristiques de la course.
2. **Règles métier dynamiques** — appliquent des coefficients transparents
   (heures de pointe, jour, météo, événement), puis la **TVA congolaise de 16 %**.

Le montant final est donc entièrement explicable : on sait exactement d'où vient
chaque franc.

---

## Documentation

- 📘 **[docs/MODE_D_EMPLOI.md](docs/MODE_D_EMPLOI.md)** — installation, lancement,
  utilisation des pages et de l'API, réentraînement, déploiement, dépannage.
- 📗 **[docs/EXPLICATIONS.md](docs/EXPLICATIONS.md)** — audit, corrections,
  architecture et logique de tarification en détail.

---

## Fonctionnalités

- Prédiction de tarif via API REST (`POST /predict`) avec ventilation
  **base HT → HT → TVA → TTC**.
- Tarification dynamique tenant compte de :
  - l'**heure** (pointe matin 06–09h, pointe soir 16–19h, mi-journée, nuit) ;
  - le **jour** de la semaine (week-end) ;
  - la **météo** (la pluie fait grimper la demande à Kinshasa) ;
  - les **événements** particuliers (jours fériés / célébrations) ;
  - la **distance**, le **trafic**, la **demande**, la **consommation** et le
    **prix du carburant**, la **vitesse moyenne**.
- **Contexte automatique** : bouton qui pré-remplit l'heure, le jour, la
  **météo temps réel** (Open-Meteo, sans clé) et le **jour férié RDC**, sans
  saisie manuelle (repli gracieux si l'API météo est injoignable).
- Suivi **GPS en temps réel** (ESP32 + module NEO-6M) avec calcul de distance
  cumulée (formule de Haversine) et affichage sur une carte Leaflet de Kinshasa.
- **Dashboard administrateur** : KPIs (trajets, revenus, précision du modèle),
  carte, graphique d'évolution des tarifs, historique des prédictions.

---

## Pile technique

- **Backend** : Python, Flask, scikit-learn (Random Forest), PostgreSQL (psycopg2)
- **Frontend** : HTML, CSS, JavaScript (Leaflet, Chart.js)
- **Matériel** : ESP32 + GPS NEO-6M (`database/ride_rate_gps.ino`)

---

## Structure du projet

```
ride-ruth/
├── backend/
│   ├── app.py               # Application Flask (sert l'API + le frontend)
│   ├── api.py               # Endpoints REST
│   ├── database.py          # Connexion + schéma PostgreSQL
│   ├── predict.py           # Modèle (base HT) + tarification dynamique
│   ├── pricing.py           # Règles métier explicites + TVA 16 %
│   ├── generate_dataset.py  # Génération du dataset d'entraînement
│   ├── train_model.py       # Entraînement + évaluation du modèle
│   ├── gps_simulator.py     # Simulateur GPS (tests locaux)
│   ├── dataset/transport.csv
│   ├── models/              # random_forest_model.pkl + metrics.json
│   └── requirements.txt
├── frontend/
│   ├── templates/           # index.html, predict.html, admin.html
│   └── static/css, static/js
├── database/
│   ├── schema.sql           # Schéma de référence
│   └── ride_rate_gps.ino    # Firmware ESP32
├── Procfile                 # Déploiement (gunicorn)
└── .env.example
```

---

## Installation et lancement (local)

### 1. Base de données

Créer une base PostgreSQL (les tables sont créées automatiquement au démarrage) :

```bash
createdb transport_db
```

### 2. Variables d'environnement

Copier `.env.example` vers `backend/.env` et renseigner vos identifiants :

```bash
cp .env.example backend/.env
```

### 3. Dépendances

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 4. (Optionnel) Régénérer le dataset et le modèle

```bash
python generate_dataset.py
python train_model.py
```

### 5. Démarrer le serveur

```bash
python app.py
```

L'application est disponible sur <http://127.0.0.1:5000> :

- `/` — présentation
- `/predict/view` — formulaire de prédiction
- `/dashboard/view` — dashboard administrateur

---

## API

| Méthode | Route         | Description                                        |
|---------|---------------|----------------------------------------------------|
| GET     | `/health`     | État de l'API                                      |
| GET     | `/context`    | Contexte automatique (heure, jour, météo temps réel, jour férié) |
| POST    | `/predict`    | Prédit un tarif (retourne la ventilation HT/TVA/TTC) |
| GET     | `/history`    | 50 dernières prédictions                           |
| GET     | `/stats`      | KPIs globaux                                        |
| GET     | `/dashboard`  | KPIs + dernier point GPS + derniers trajets        |
| POST    | `/gps`        | Enregistre une position GPS                        |
| GET     | `/gps`        | Dernière position GPS connue                       |

### Exemple `POST /predict`

```json
{
  "heure": 17, "jour_semaine": 1, "trafic": 6, "demande": 6,
  "distance": 8, "carburant": 1.0, "prix_carburant": 3000,
  "vitesse_moyenne": 25, "meteo": "pluie", "evenement": 1
}
```

Réponse (extrait) :

```json
{
  "tarif": 34904.77,
  "detail": {
    "tarif_base_ht": 13226.51,
    "coefficient_total": 2.275,
    "tarif_ht": 30090.32,
    "tva": 4814.45,
    "tarif_ttc": 34904.77,
    "taux_tva": 0.16
  }
}
```

---

## Déploiement

Le `Procfile` fournit une commande de production avec **gunicorn** :

```
web: gunicorn --chdir backend app:app
```

Définissez les variables d'environnement (`DATABASE_URL` ou `DB_*`) sur votre
plateforme (Render, Railway, etc.).

---

## Le modèle IA

- **Cible** : `tarif_base_ht` (tarif de base hors taxe).
- **Variables** : distance, carburant, prix_carburant, trafic, demande, vitesse_moyenne.
- **Algorithme** : `RandomForestRegressor` (scikit-learn).
- **Performance** (jeu de test) : R² ≈ 0,99 — voir `backend/models/metrics.json`.

Les effets « heure de pointe », météo, événement et la TVA ne sont **pas** appris
par le modèle : ils sont appliqués par `pricing.py` sous forme de règles
explicites, ce qui les rend contrôlables et auditables.
