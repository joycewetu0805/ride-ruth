"""Tests du calendrier des jours fériés RDC."""

from datetime import date

from holidays import is_holiday, holiday_name, get_evenement


def test_fete_independance_est_feriee():
    d = date(2026, 6, 30)
    assert is_holiday(d)
    assert holiday_name(d) == "Fête de l'Indépendance"
    assert get_evenement(d) == 1


def test_nouvel_an_et_noel():
    assert get_evenement(date(2026, 1, 1)) == 1
    assert get_evenement(date(2026, 12, 25)) == 1


def test_jour_ordinaire_non_ferie():
    d = date(2026, 3, 12)
    assert not is_holiday(d)
    assert holiday_name(d) is None
    assert get_evenement(d) == 0
