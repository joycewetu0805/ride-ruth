"""
Tests des règles métier de tarification (module pricing).
Ces tests sont purs (ni base de données, ni modèle) : rapides et déterministes.
"""

import pytest

from pricing import (
    TVA_RATE,
    apply_dynamic_pricing,
    heure_multiplier,
    meteo_multiplier,
)


BASE = 10000.0


def _coef(heure=10, jour=1, meteo="normal", evenement=0):
    return apply_dynamic_pricing(BASE, heure, jour, meteo, evenement)["coefficient_total"]


def test_tva_est_bien_16_pourcent():
    r = apply_dynamic_pricing(BASE, heure=10, jour_semaine=1, meteo="normal", evenement=0)
    assert TVA_RATE == 0.16
    assert r["tva"] == pytest.approx(r["tarif_ht"] * 0.16, rel=1e-6)
    assert r["tarif_ttc"] == pytest.approx(r["tarif_ht"] + r["tva"], rel=1e-6)


def test_heure_de_pointe_plus_chere_que_heure_creuse():
    assert _coef(heure=17) > _coef(heure=10)   # pointe soir > creux
    assert _coef(heure=8) > _coef(heure=10)    # pointe matin > creux


def test_pluie_augmente_le_tarif():
    assert _coef(meteo="pluie") > _coef(meteo="normal")
    assert _coef(meteo="chaud") > _coef(meteo="normal")


def test_evenement_augmente_le_tarif():
    assert _coef(evenement=1) > _coef(evenement=0)


def test_week_end_applique_une_reduction():
    assert _coef(jour=7) < _coef(jour=1)


def test_coefficient_total_est_le_produit_des_coefficients():
    r = apply_dynamic_pricing(BASE, heure=17, jour_semaine=7, meteo="pluie", evenement=1)
    c = r["coefficients"]
    attendu = (
        c["heure"]["valeur"]
        * c["jour"]["valeur"]
        * c["meteo"]["valeur"]
        * c["evenement"]["valeur"]
    )
    # coefficient_total est arrondi à 3 décimales -> tolérance absolue.
    assert r["coefficient_total"] == pytest.approx(attendu, abs=1e-3)


def test_meteo_invalide_leve_une_erreur():
    with pytest.raises(ValueError):
        meteo_multiplier("brouillard")


def test_bornes_heure_de_pointe():
    assert heure_multiplier(6)[1] == "pointe_matin"
    assert heure_multiplier(9)[1] == "pointe_matin"
    assert heure_multiplier(16)[1] == "pointe_soir"
    assert heure_multiplier(19)[1] == "pointe_soir"
    assert heure_multiplier(3)[1] == "nuit"
    assert heure_multiplier(11)[1] == "heure_creuse"
