"""
Génération d'un jeu de données synthétique pour l'entraînement du modèle.

Le modèle apprend un *tarif de base HT* qui dépend UNIQUEMENT des
caractéristiques physiques/économiques de la course :
    distance, carburant, prix_carburant, trafic, demande, vitesse_moyenne.

Les effets « heure de pointe », météo, événement et la TVA ne sont PAS
inclus ici : ils sont appliqués séparément par le module `pricing.py`
sous forme de règles métier explicites et contrôlables.

Le tarif de base est volontairement bruité (aléa de marché) pour donner
un vrai travail de régression au Random Forest.
"""

import random
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_PATH = BASE_DIR / "dataset" / "transport.csv"

# Économie de référence (ordres de grandeur Kinshasa, en Francs Congolais).
PRISE_EN_CHARGE = 1000       # forfait de prise en charge
PRIX_PAR_KM = 700            # FC par km
PRIME_TRAFIC = 250           # FC par niveau de trafic (1-10)
PRIME_DEMANDE = 300          # FC par niveau de demande (1-10)


def generer_ligne():
    distance = round(random.uniform(1.5, 25.0), 1)

    # Prix du carburant réaliste et VARIABLE (essence à Kinshasa).
    prix_carburant = random.choice([2900, 3000, 3100, 3225, 3350])

    trafic = random.randint(1, 10)
    demande = random.randint(1, 10)

    # La vitesse moyenne chute quand le trafic augmente.
    vitesse_moyenne = round(
        max(8.0, 45.0 - trafic * 3.0 + random.uniform(-4, 4)),
        1,
    )

    # Consommation : dépend de la distance ET du trafic (plus d'embouteillage,
    # plus de consommation par km), avec un aléa moteur/conduite.
    conso_par_km = 0.09 + trafic * 0.006 + random.uniform(-0.01, 0.01)
    carburant = round(distance * conso_par_km, 2)

    # Coût du temps : une vitesse faible (congestion) coûte plus cher.
    cout_temps = max(0.0, (35.0 - vitesse_moyenne)) * 40

    tarif_base_ht = (
        PRISE_EN_CHARGE
        + distance * PRIX_PAR_KM
        + carburant * prix_carburant
        + trafic * PRIME_TRAFIC
        + demande * PRIME_DEMANDE
        + cout_temps
    )

    # Aléa de marché (+/- 5 %).
    tarif_base_ht *= random.uniform(0.95, 1.05)

    return {
        "distance": distance,
        "carburant": carburant,
        "prix_carburant": prix_carburant,
        "trafic": trafic,
        "demande": demande,
        "vitesse_moyenne": vitesse_moyenne,
        "tarif_base_ht": round(tarif_base_ht),
    }


def main(n=2000, seed=42):
    random.seed(seed)

    rows = [generer_ligne() for _ in range(n)]

    df = pd.DataFrame(rows)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"{len(df)} lignes générées -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
