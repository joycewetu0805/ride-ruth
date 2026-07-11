"""
Tests de l'API Flask via le client de test.

- Les routes sans base de données (/health, pages, validation) sont toujours testées.
- Le test d'intégration /predict (écriture en base) n'est exécuté que si une
  base PostgreSQL est joignable (cas de la CI, qui fournit un service postgres).
"""

import pytest

from app import app as flask_app
from database import get_connection


def _db_disponible():
    try:
        conn = get_connection()
        conn.close()
        return True
    except Exception:
        return False


DB_OK = _db_disponible()


@pytest.fixture
def client():
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_pages_sont_servies(client):
    for route in ("/", "/predict/view", "/dashboard/view"):
        assert client.get(route).status_code == 200


def test_context_renvoie_le_contexte(client):
    resp = client.get("/context")
    assert resp.status_code == 200

    data = resp.get_json()
    assert 0 <= data["heure"] <= 23
    assert 1 <= data["jour_semaine"] <= 7
    assert data["meteo"] in ("normal", "chaud", "pluie")
    assert data["evenement"] in (0, 1)
    assert "details" in data


def test_predict_sans_donnees_renvoie_400(client):
    assert client.post("/predict", json={}).status_code == 400


def test_predict_valeurs_hors_bornes_renvoie_400(client):
    payload = {
        "heure": 8, "jour_semaine": 1, "trafic": 99, "demande": 5,
        "distance": 6, "carburant": 0.8, "prix_carburant": 3000,
        "vitesse_moyenne": 30, "meteo": "normal", "evenement": 0,
    }
    assert client.post("/predict", json=payload).status_code == 400


@pytest.mark.skipif(not DB_OK, reason="Base de données non disponible")
def test_predict_integration(client):
    payload = {
        "heure": 17, "jour_semaine": 1, "trafic": 6, "demande": 6,
        "distance": 8, "carburant": 1.0, "prix_carburant": 3000,
        "vitesse_moyenne": 25, "meteo": "pluie", "evenement": 1,
    }
    resp = client.post("/predict", json=payload)
    assert resp.status_code == 201

    data = resp.get_json()
    detail = data["detail"]
    assert data["tarif"] == detail["tarif_ttc"]
    assert detail["taux_tva"] == 0.16
    assert detail["tarif_ttc"] > detail["tarif_ht"] > detail["tarif_base_ht"]
