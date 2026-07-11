from predict import predict_tarif

tarif = predict_tarif(

    heure=8,

    jour_semaine=1,

    trafic=5,

    demande=5,

    distance=6,

    carburant=5,

    prix_carburant=2800,

    vitesse_moyenne=35,

    meteo="normal",

    evenement=0

)

print(
    "Tarif prédit :",
    round(tarif,2),
    "FC"
)