"""
Entraînement du modèle de tarif de base HT (Random Forest).

Le modèle ne prédit QUE le tarif de base hors taxe à partir des
caractéristiques de la course. La tarification dynamique (heure de pointe,
météo, événement) et la TVA sont gérées par `pricing.py`.
"""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "dataset" / "transport.csv"
MODEL_PATH = BASE_DIR / "models" / "random_forest_model.pkl"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"

# Caractéristiques utilisées par le modèle (ordre = ordre attendu à la prédiction).
FEATURES = [
    "distance",
    "carburant",
    "prix_carburant",
    "trafic",
    "demande",
    "vitesse_moyenne",
]
TARGET = "tarif_base_ht"


def main():
    data = pd.read_csv(DATASET_PATH)

    X = data[FEATURES]
    y = data[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
    )

    model = RandomForestRegressor(
        n_estimators=300,
        max_depth=14,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = mean_squared_error(y_test, predictions) ** 0.5
    r2 = r2_score(y_test, predictions)

    print("\n====== RESULTATS (tarif de base HT) ======\n")
    print("MAE  :", round(mae, 2), "FC")
    print("RMSE :", round(rmse, 2), "FC")
    print("R2   :", round(r2, 4))

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    # Précision affichée dans le dashboard = R² réel (borné à [0, 100]).
    metrics = {
        "mae": round(float(mae), 2),
        "rmse": round(float(rmse), 2),
        "r2": round(float(r2), 4),
        "precision": max(0, min(100, round(float(r2) * 100))),
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2))

    print("\nModele sauvegarde ->", MODEL_PATH)
    print("Metriques sauvegardees ->", METRICS_PATH)


if __name__ == "__main__":
    main()
