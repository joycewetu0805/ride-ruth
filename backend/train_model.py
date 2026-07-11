import pandas as pd

import joblib

from sklearn.ensemble import RandomForestRegressor

from sklearn.model_selection import train_test_split

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

# Chargement du dataset

data = pd.read_csv(
    "dataset/transport.csv"
)

# Encodage météo

data["meteo"] = data["meteo"].map({
    "normal":0,
    "chaud":1,
    "pluie":2
})

# Variables d'entrée

X = data[[
    "heure",
    "jour_semaine",
    "trafic",
    "demande",
    "distance",
    "carburant",
    "prix_carburant",
    "vitesse_moyenne",
    "meteo",
    "evenement"
]]

# Variable cible

y = data["tarif"]

# Découpage

X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,

    test_size=0.2,

    random_state=42

)

# Création du modèle

model = RandomForestRegressor(

    n_estimators=300,

    max_depth=12,

    random_state=42

)

# Entraînement

model.fit(
    X_train,
    y_train
)

# Prédictions

predictions = model.predict(
    X_test
)

# Évaluation

mae = mean_absolute_error(
    y_test,
    predictions
)

rmse = mean_squared_error(
    y_test,
    predictions
) ** 0.5

r2 = r2_score(
    y_test,
    predictions
)

print("\n====== RESULTATS ======\n")

print("MAE :", round(mae,2))

print("RMSE :", round(rmse,2))

print("R² :", round(r2,4))

# Sauvegarde

joblib.dump(

    model,

    "models/random_forest_model.pkl"

)

print(
    "\nModele sauvegarde avec succes"
)