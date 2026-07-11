import random
import pandas as pd

rows = []

for i in range(1000):

    heure = random.randint(5,22)

    jour = random.randint(1,7)

    trafic = random.randint(1,10)

    demande = random.randint(1,10)

    distance = random.randint(2,20)

    carburant = round(
        distance / random.uniform(1,1.5),
        1
    )

    prix_carburant = 2800

    vitesse = random.randint(15,45)

    meteo = random.choice(
        ["normal","chaud","pluie"]
    )

    evenement = random.randint(0,1)

    cout_carburant = carburant * 2800

    cout_distance = distance * 500

    prime_trafic = trafic * 1000

    prime_demande = demande * 1200

    tarif_ht = (
        cout_carburant
        + cout_distance
        + prime_trafic
        + prime_demande
    )

    tarif = tarif_ht * 1.16

    rows.append([
        heure,
        jour,
        trafic,
        demande,
        distance,
        carburant,
        prix_carburant,
        vitesse,
        meteo,
        evenement,
        round(tarif)
    ])

df = pd.DataFrame(
    rows,
    columns=[
        "heure",
        "jour_semaine",
        "trafic",
        "demande",
        "distance",
        "carburant",
        "prix_carburant",
        "vitesse_moyenne",
        "meteo",
        "evenement",
        "tarif"
    ]
)

df.to_csv(
    "backend/dataset/transport.csv",
    index=False
)

print(
    "1000 lignes générées"
)