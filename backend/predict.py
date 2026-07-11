"""
Prédiction du tarif d'une course.

Étape 1 : le modèle Random Forest estime un tarif de base HT à partir des
          caractéristiques de la course.
Étape 2 : `pricing.py` applique la tarification dynamique (heure de pointe,
          jour, météo, événement) puis la TVA 16 %.
"""

from pathlib import Path

import joblib
import pandas as pd

from pricing import apply_dynamic_pricing


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "random_forest_model.pkl"

model = joblib.load(MODEL_PATH)

# Doit correspondre à l'ordre des features d'entraînement (train_model.py).
FEATURES = [
    "distance",
    "carburant",
    "prix_carburant",
    "trafic",
    "demande",
    "vitesse_moyenne",
]


def predict_base_ht(
    distance,
    carburant,
    prix_carburant,
    trafic,
    demande,
    vitesse_moyenne,
):
    """Tarif de base HT prédit par le modèle (sans surge ni TVA)."""
    input_data = pd.DataFrame([{
        "distance": float(distance),
        "carburant": float(carburant),
        "prix_carburant": float(prix_carburant),
        "trafic": float(trafic),
        "demande": float(demande),
        "vitesse_moyenne": float(vitesse_moyenne),
    }])[FEATURES]

    prediction = model.predict(input_data)

    return max(0.0, float(prediction[0]))


def predict_tarif(
    heure,
    jour_semaine,
    trafic,
    demande,
    distance,
    carburant,
    prix_carburant,
    vitesse_moyenne,
    meteo,
    evenement,
):
    """
    Retourne le détail complet du tarif (base HT, coefficients, HT, TVA, TTC).
    Le montant facturable est la clé `tarif_ttc`.
    """
    base_ht = predict_base_ht(
        distance=distance,
        carburant=carburant,
        prix_carburant=prix_carburant,
        trafic=trafic,
        demande=demande,
        vitesse_moyenne=vitesse_moyenne,
    )

    return apply_dynamic_pricing(
        tarif_base_ht=base_ht,
        heure=heure,
        jour_semaine=jour_semaine,
        meteo=meteo,
        evenement=evenement,
    )
