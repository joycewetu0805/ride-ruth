"""
Petit test manuel de la chaîne de prédiction (modèle + tarification dynamique).
Lancer depuis le dossier backend/ :  python test_prediction.py
"""

from predict import predict_tarif


detail = predict_tarif(
    heure=17,           # pointe du soir
    jour_semaine=1,
    trafic=6,
    demande=6,
    distance=8,
    carburant=1.0,
    prix_carburant=3000,
    vitesse_moyenne=25,
    meteo="pluie",      # forte hausse à Kinshasa
    evenement=0,
)

print("Tarif de base HT :", detail["tarif_base_ht"], "FC")
print("Coefficient dynamique : x", detail["coefficient_total"])
print("Montant HT :", detail["tarif_ht"], "FC")
print("TVA (16%) :", detail["tva"], "FC")
print("TOTAL TTC :", detail["tarif_ttc"], "FC")
