"""
Tests de la chaîne de prédiction (modèle Random Forest + tarification).
Nécessite le modèle entraîné (backend/models/random_forest_model.pkl), présent
dans le dépôt. Aucune base de données requise.
"""

import pytest

from predict import predict_tarif


def _course(**kw):
    base = dict(
        heure=11, jour_semaine=1, trafic=5, demande=5, distance=6,
        carburant=0.8, prix_carburant=3000, vitesse_moyenne=30,
        meteo="normal", evenement=0,
    )
    base.update(kw)
    return predict_tarif(**base)


def test_structure_du_resultat():
    r = _course()
    for cle in ("tarif_base_ht", "tarif_ht", "tva", "tarif_ttc", "coefficient_total"):
        assert cle in r
    assert r["tarif_ttc"] > 0
    assert r["tarif_ttc"] == pytest.approx(r["tarif_ht"] + r["tva"], rel=1e-6)


def test_heure_de_pointe_augmente_le_ttc():
    creux = _course(heure=11)["tarif_ttc"]
    pointe = _course(heure=17)["tarif_ttc"]
    assert pointe > creux


def test_pluie_augmente_le_ttc():
    normal = _course(meteo="normal")["tarif_ttc"]
    pluie = _course(meteo="pluie")["tarif_ttc"]
    assert pluie > normal


def test_distance_plus_longue_coute_plus_cher():
    court = _course(distance=3, carburant=0.4)["tarif_base_ht"]
    long = _course(distance=20, carburant=2.4)["tarif_base_ht"]
    assert long > court
