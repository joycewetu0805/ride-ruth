from pathlib import Path

import joblib
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "random_forest_model.pkl"

model = joblib.load(MODEL_PATH)

METEO_MAPPING = {
    "normal": 0,
    "chaud": 1,
    "pluie": 2,
}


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
    meteo_normalisee = str(meteo).strip().lower()

    if meteo_normalisee not in METEO_MAPPING:
        raise ValueError(
            "La météo doit être 'normal', 'chaud' ou 'pluie'."
        )

    input_data = pd.DataFrame([{
        "heure": float(heure),
        "jour_semaine": int(jour_semaine),
        "trafic": float(trafic),
        "demande": float(demande),
        "distance": float(distance),
        "carburant": float(carburant),
        "prix_carburant": float(prix_carburant),
        "vitesse_moyenne": float(vitesse_moyenne),
        "meteo": METEO_MAPPING[meteo_normalisee],
        "evenement": int(evenement),
    }])

    prediction = model.predict(input_data)

    return max(0, float(prediction[0]))