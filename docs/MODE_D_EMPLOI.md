# Mode d'emploi — Ride Ruth

Guide pratique pour installer, lancer et utiliser le système de tarification
dynamique. Pour comprendre la conception et l'historique du projet, voir
[`EXPLICATIONS.md`](EXPLICATIONS.md).

---

## 1. Prérequis

- **Python 3.11** (ou 3.10+)
- **PostgreSQL 14+** (installé et démarré)
- **Git**
- Un navigateur web récent
- (Facultatif) Une carte **ESP32 + module GPS NEO-6M** pour la position réelle

---

## 2. Installation pas à pas

### a) Récupérer le projet
```bash
git clone https://github.com/joycewetu0805/ride-ruth.git
cd ride-ruth
```

### b) Créer la base de données
```bash
createdb transport_db
```
> Les tables sont créées **automatiquement** au premier démarrage de
> l'application. Le fichier `database/schema.sql` documente le schéma.

### c) Configurer les variables d'environnement
```bash
cp .env.example backend/.env
```
Puis éditez `backend/.env` :
```ini
DB_HOST=localhost
DB_PORT=5432
DB_NAME=transport_db
DB_USER=postgres
DB_PASSWORD=votre_mot_de_passe
PORT=5000
FLASK_DEBUG=1        # 1 en développement, 0 en production
```

### d) Installer les dépendances Python
```bash
cd backend
python -m venv .venv
source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
```

---

## 3. Lancer l'application
```bash
# depuis le dossier backend/, l'environnement virtuel activé
python app.py
```
Ouvrez **http://127.0.0.1:5000**.

| Page                    | URL                | Rôle                        |
|-------------------------|--------------------|-----------------------------|
| Accueil                 | `/`                | Présentation                |
| Prédiction              | `/predict/view`    | Calculer un tarif           |
| Dashboard administrateur | `/dashboard/view` | Suivi, carte, historique    |

---

## 4. Utiliser les pages

### Page « Prédiction »

**Astuce — contexte automatique.** Cliquez sur **« 📍 Remplir le contexte
automatiquement »** : l'heure, le jour, la météo (temps réel) et le jour férié
sont récupérés et renseignés pour vous. Vous n'avez plus qu'à saisir les
caractéristiques de la course (distance, carburant…). Si l'API météo est
injoignable, la météo retombe sur « normal ».

Sinon, renseignez les champs manuellement puis cliquez sur **Calculer le tarif** :

- **Heure** (0–23), **Jour** (1 = lundi … 7 = dimanche)
- **Trafic** et **Demande** (échelle 1–10)
- **Distance** (km), **Carburant estimé** (L), **Prix carburant** (FC/L)
- **Vitesse moyenne** (km/h)
- **Météo** (normal / chaud / pluie), **Événement** (aucun / jour férié)

Le résultat affiche la **ventilation** :
```
Tarif de base HT      : 11 433 FC
Coefficient dynamique : ×1.4 (pointe_soir, meteo_normale)
Montant HT            : 16 006 FC
TVA (16 %)            :  2 561 FC
Total TTC             : 18 567 FC
```

### Page « Dashboard »
Se met à jour automatiquement (toutes les 5 s) :
- **KPIs** : nombre de trajets, revenus journalier/mensuel, précision du modèle.
- **Position GPS** et **carte de Kinshasa** (dernier point reçu).
- **Graphique** d'évolution des tarifs.
- **Historique** des dernières prédictions.
- **Statut serveur** (✅ / ❌).

> La carte et le graphique utilisent Leaflet et Chart.js via CDN : une connexion
> Internet est nécessaire pour qu'ils s'affichent.

---

## 5. Utiliser l'API directement

| Méthode | Route         | Description                            |
|---------|---------------|----------------------------------------|
| GET     | `/health`     | État de l'API                          |
| GET     | `/context`    | Contexte auto (heure, jour, météo, jour férié RDC) |
| POST    | `/predict`    | Prédire un tarif (ventilation HT/TVA/TTC) |
| GET     | `/history`    | 50 dernières prédictions               |
| GET     | `/stats`      | KPIs globaux                           |
| GET     | `/dashboard`  | KPIs + dernier GPS + derniers trajets  |
| POST    | `/gps`        | Enregistrer une position GPS           |
| GET     | `/gps`        | Dernière position connue               |

### Exemple : prédire un tarif
```bash
curl -X POST http://127.0.0.1:5000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "heure": 17, "jour_semaine": 1, "trafic": 6, "demande": 6,
    "distance": 8, "carburant": 1.0, "prix_carburant": 3000,
    "vitesse_moyenne": 25, "meteo": "pluie", "evenement": 1
  }'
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

### Exemple : envoyer une position GPS
```bash
curl -X POST http://127.0.0.1:5000/gps \
  -H "Content-Type: application/json" \
  -d '{"latitude": -4.325, "longitude": 15.322, "speed": 30}'
```

---

## 6. Position GPS : ESP32 ou simulateur

### Simulateur (sans matériel)
Pour tester le suivi sur la carte sans ESP32, dans un second terminal :
```bash
cd backend
python gps_simulator.py
```
Il envoie des positions autour de Kinshasa toutes les 5 secondes.

### Carte réelle ESP32 + NEO-6M
Le firmware `database/ride_rate_gps.ino` lit le GPS et envoie les coordonnées à
`POST /gps`. Adaptez-y le SSID Wi-Fi, le mot de passe et l'URL de l'API, puis
téléversez-le via l'IDE Arduino.

---

## 7. Réentraîner le modèle IA

Après avoir modifié la logique de génération ou les paramètres :
```bash
cd backend
python generate_dataset.py   # régénère dataset/transport.csv
python train_model.py        # réentraîne + met à jour models/
```
Les métriques (R², MAE) s'affichent et sont enregistrées dans
`models/metrics.json` (la précision du dashboard en découle).

**Ajuster la tarification dynamique** : modifiez les coefficients en tête de
`backend/pricing.py` (heures de pointe, pluie, événement…). Aucun réentraînement
n'est nécessaire, ces règles sont indépendantes du modèle.

---

## 8. Lancer les tests
```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```
Le test d'intégration de l'API ne s'exécute que si une base PostgreSQL est
joignable (sinon il est ignoré automatiquement).

---

## 9. Déploiement (Render, Railway…)

Le `Procfile` fournit la commande de production :
```
web: gunicorn --chdir backend app:app
```
Sur la plateforme :
1. Renseignez les variables d'environnement (`DB_*` **ou** `DATABASE_URL`).
2. Mettez `FLASK_DEBUG=0`.
3. Commande de build : `pip install -r backend/requirements.txt`.
4. La commande de démarrage est fournie par le `Procfile`.

---

## 10. Dépannage (FAQ)

| Symptôme | Cause probable / solution |
|----------|---------------------------|
| `TemplateNotFound` | Lancez l'app depuis `backend/` (`python app.py`). |
| Connexion base refusée | PostgreSQL n'est pas démarré, ou `backend/.env` incorrect. |
| Le dashboard reste vide | Vérifiez que le serveur tourne ; ouvrez la console du navigateur. |
| Carte / graphique absents | Pas d'accès Internet (Leaflet/Chart.js sont chargés via CDN). |
| `ModuleNotFoundError` | L'environnement virtuel n'est pas activé, ou dépendances non installées. |
| La précision affiche 0 % | Lancez `python train_model.py` pour générer `models/metrics.json`. |
| Erreur 400 sur `/predict` | Un champ manque ou est hors bornes (trafic/demande doivent être 1–10). |
