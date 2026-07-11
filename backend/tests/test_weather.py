"""
Tests du service météo. La logique de conversion est testée sans réseau ;
l'appel HTTP est simulé (monkeypatch) pour ne dépendre d'aucune API externe.
"""

import weather
from weather import map_weather, get_current_weather


def test_map_weather_pluie_par_precipitation():
    assert map_weather(25, 0.4, 2) == "pluie"


def test_map_weather_pluie_par_code():
    assert map_weather(24, 0, 63) == "pluie"     # code 63 = pluie
    assert map_weather(24, 0, 95) == "pluie"     # code 95 = orage


def test_map_weather_chaud():
    assert map_weather(33, 0, 1) == "chaud"


def test_map_weather_normal():
    assert map_weather(27, 0, 1) == "normal"
    assert map_weather(None, None, None) == "normal"


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def test_get_current_weather_succes(monkeypatch):
    payload = {"current": {"temperature_2m": 34.0, "precipitation": 0.0, "weather_code": 1}}
    monkeypatch.setattr(weather.requests, "get", lambda *a, **k: _FakeResponse(payload))

    result = get_current_weather()
    assert result["source"] == "open-meteo"
    assert result["meteo"] == "chaud"
    assert result["temperature"] == 34.0


def test_get_current_weather_repli_sur_erreur(monkeypatch):
    def _boom(*a, **k):
        raise RuntimeError("réseau coupé")

    monkeypatch.setattr(weather.requests, "get", _boom)

    result = get_current_weather()
    assert result["source"] == "fallback"
    assert result["meteo"] == "normal"
