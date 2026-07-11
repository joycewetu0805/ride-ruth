import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from flask import Blueprint, jsonify, request

from database import get_connection, get_last_gps, save_gps, save_prediction
from predict import predict_tarif


api = Blueprint("api", __name__)

METRICS_PATH = Path(__file__).resolve().parent / "models" / "metrics.json"


def get_model_precision():
    """Précision du modèle (R² en %) issue de l'entraînement, si disponible."""
    try:
        metrics = json.loads(METRICS_PATH.read_text())
        return metrics.get("precision", 0)
    except (OSError, ValueError):
        return 0


def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Calcule la distance en kilomètres entre deux coordonnées GPS.
    """
    earth_radius_km = 6371.0

    lat1_rad = radians(lat1)
    lon1_rad = radians(lon1)
    lat2_rad = radians(lat2)
    lon2_rad = radians(lon2)

    delta_lat = lat2_rad - lat1_rad
    delta_lon = lon2_rad - lon1_rad

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1_rad)
        * cos(lat2_rad)
        * sin(delta_lon / 2) ** 2
    )

    c = 2 * asin(sqrt(a))

    return earth_radius_km * c


def clamp(value, minimum, maximum):
    return max(minimum, min(value, maximum))


@api.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "message": "API Ride Rate opérationnelle",
    })


@api.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "erreur": "Aucune donnée JSON fournie."
        }), 400

    required_fields = [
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
    ]

    missing_fields = [
        field for field in required_fields
        if field not in data
    ]

    if missing_fields:
        return jsonify({
            "erreur": "Certains champs sont manquants.",
            "champs_manquants": missing_fields,
        }), 400

    try:
        heure = int(data["heure"])
        jour_semaine = int(data["jour_semaine"])
        trafic = int(data["trafic"])
        demande = int(data["demande"])
        distance = float(data["distance"])
        carburant = float(data["carburant"])
        prix_carburant = float(data["prix_carburant"])
        vitesse_moyenne = float(data["vitesse_moyenne"])
        meteo = str(data["meteo"]).strip().lower()
        evenement = int(data["evenement"])

        if not 0 <= heure <= 23:
            raise ValueError("L'heure doit être comprise entre 0 et 23.")

        if not 1 <= jour_semaine <= 7:
            raise ValueError(
                "Le jour de la semaine doit être compris entre 1 et 7."
            )

        if not 1 <= trafic <= 10:
            raise ValueError("Le trafic doit être compris entre 1 et 10.")

        if not 1 <= demande <= 10:
            raise ValueError("La demande doit être comprise entre 1 et 10.")

        if distance < 0:
            raise ValueError("La distance ne peut pas être négative.")

        if carburant < 0 or prix_carburant < 0 or vitesse_moyenne < 0:
            raise ValueError("Les valeurs numériques ne peuvent pas être négatives.")

        if evenement not in (0, 1):
            raise ValueError("L'événement doit valoir 0 ou 1.")

        detail = predict_tarif(
            heure=heure,
            jour_semaine=jour_semaine,
            trafic=trafic,
            demande=demande,
            distance=distance,
            carburant=carburant,
            prix_carburant=prix_carburant,
            vitesse_moyenne=vitesse_moyenne,
            meteo=meteo,
            evenement=evenement,
        )

        prediction_id = save_prediction({
            "heure": heure,
            "jour_semaine": jour_semaine,
            "trafic": trafic,
            "demande": demande,
            "distance": distance,
            "carburant": carburant,
            "prix_carburant": prix_carburant,
            "vitesse_moyenne": vitesse_moyenne,
            "meteo": meteo,
            "evenement": evenement,
            "tarif_base_ht": detail["tarif_base_ht"],
            "tarif_ht": detail["tarif_ht"],
            "tva": detail["tva"],
            "tarif": detail["tarif_ttc"],
        })

        return jsonify({
            "message": "Tarif prédit avec succès.",
            "prediction_id": prediction_id,
            "tarif": detail["tarif_ttc"],
            "detail": detail,
            "devise": "FC",
        }), 201

    except (TypeError, ValueError) as error:
        return jsonify({
            "erreur": str(error)
        }), 400

    except Exception as error:
        print("Erreur de prédiction :", error)

        return jsonify({
            "erreur": "Erreur interne pendant la prédiction."
        }), 500


@api.route("/history", methods=["GET"])
def history():
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                id,
                heure,
                jour_semaine,
                trafic,
                demande,
                distance,
                carburant,
                prix_carburant,
                vitesse_moyenne,
                meteo,
                evenement,
                tarif,
                created_at
            FROM predictions
            ORDER BY id DESC
            LIMIT 50
        """)

        rows = cursor.fetchall()

        history_data = []

        for row in rows:
            history_data.append({
                "id": row[0],
                "heure": row[1],
                "jour_semaine": row[2],
                "trafic": row[3],
                "demande": row[4],
                "distance": round(float(row[5]), 3),
                "carburant": float(row[6]),
                "prix_carburant": float(row[7]),
                "vitesse_moyenne": float(row[8]),
                "meteo": row[9],
                "evenement": row[10],
                "tarif": round(float(row[11]), 2),
                "created_at": row[12].isoformat(),
            })

        return jsonify(history_data)

    except Exception as error:
        print("Erreur historique :", error)

        return jsonify({
            "erreur": "Impossible de récupérer l'historique."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()


@api.route("/gps", methods=["POST"])
def gps():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({
            "erreur": "Aucune donnée GPS fournie."
        }), 400

    required_fields = ["latitude", "longitude"]

    missing_fields = [
        field for field in required_fields
        if field not in data
    ]

    if missing_fields:
        return jsonify({
            "erreur": "Coordonnées GPS incomplètes.",
            "champs_manquants": missing_fields,
        }), 400

    try:
        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
        speed = float(data.get("speed", 0))

        if not -90 <= latitude <= 90:
            raise ValueError("Latitude invalide.")

        if not -180 <= longitude <= 180:
            raise ValueError("Longitude invalide.")

        speed = max(0, speed)

        last_gps = get_last_gps()

        distance_segment = 0.0
        distance_totale = 0.0

        if last_gps:
            last_latitude = float(last_gps["latitude"])
            last_longitude = float(last_gps["longitude"])
            previous_total = float(last_gps["distance_totale"] or 0)

            distance_segment = haversine_distance(
                last_latitude,
                last_longitude,
                latitude,
                longitude,
            )

            # Ignore les sauts GPS manifestement impossibles.
            if distance_segment > 2:
                distance_segment = 0.0

            distance_totale = previous_total + distance_segment

        gps_id = save_gps(
            latitude=latitude,
            longitude=longitude,
            speed=speed,
            distance_segment=distance_segment,
            distance_totale=distance_totale,
        )

        return jsonify({
            "message": "Position GPS enregistrée avec succès.",
            "gps_id": gps_id,
            "latitude": latitude,
            "longitude": longitude,
            "speed": round(speed, 2),
            "distance_segment_km": round(distance_segment, 4),
            "distance_totale_km": round(distance_totale, 4),
        }), 201

    except (TypeError, ValueError) as error:
        return jsonify({
            "erreur": str(error)
        }), 400

    except Exception as error:
        print("Erreur GPS :", error)

        return jsonify({
            "erreur": "Erreur interne pendant l'enregistrement GPS."
        }), 500


@api.route("/gps", methods=["GET"])
def get_gps():
    gps_data = get_last_gps()

    if gps_data is None:
        return jsonify({
            "message": "Aucune position GPS enregistrée.",
            "latitude": 0,
            "longitude": 0,
            "speed": 0,
            "distance_segment_km": 0,
            "distance_totale_km": 0,
        })

    return jsonify({
        "latitude": float(gps_data["latitude"]),
        "longitude": float(gps_data["longitude"]),
        "speed": float(gps_data["speed"]),
        "date": gps_data["created_at"].isoformat(),
        "distance_segment_km": round(float(gps_data["distance_segment"] or 0), 4),
        "distance_totale_km": round(float(gps_data["distance_totale"] or 0), 4),
    })



@api.route("/stats", methods=["GET"])
def stats():
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*),
                COALESCE(
                    SUM(tarif) FILTER (
                        WHERE created_at::date = CURRENT_DATE
                    ),
                    0
                ),
                COALESCE(
                    SUM(tarif) FILTER (
                        WHERE DATE_TRUNC('month', created_at)
                              = DATE_TRUNC('month', CURRENT_TIMESTAMP)
                    ),
                    0
                )
            FROM predictions
        """)

        row = cursor.fetchone()

        return jsonify({
            "trajets_totaux": row[0],
            "revenu_journalier": round(float(row[1]), 2),
            "revenu_mensuel": round(float(row[2]), 2),
            "devise": "FC",
            "precision_modele": get_model_precision(),
        })

    except Exception as error:
        print("Erreur statistiques :", error)

        return jsonify({
            "erreur": "Impossible de calculer les statistiques."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()


@api.route("/dashboard", methods=["GET"])
def dashboard():
    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*),
                COALESCE(
                    SUM(tarif) FILTER (
                        WHERE created_at::date = CURRENT_DATE
                    ),
                    0
                ),
                COALESCE(
                    SUM(tarif) FILTER (
                        WHERE DATE_TRUNC('month', created_at)
                              = DATE_TRUNC('month', CURRENT_TIMESTAMP)
                    ),
                    0
                )
            FROM predictions
        """)

        stats_data = cursor.fetchone()

        cursor.execute("""
            SELECT
                id,
                heure,
                trafic,
                distance,
                tarif,
                created_at
            FROM predictions
            ORDER BY id DESC
            LIMIT 10
        """)

        rows = cursor.fetchall()

        derniers_trajets = []

        for row in rows:
            derniers_trajets.append({
                "id": row[0],
                "heure": row[1],
                "trafic": row[2],
                "distance": round(float(row[3]), 2),
                "tarif": round(float(row[4]), 2),
                "date": row[5].isoformat(),
            })

        last_gps = get_last_gps()

        return jsonify({
            "kpis": {
                "trajets_totaux": stats_data[0],
                "revenu_journalier": round(
                    float(stats_data[1]),
                    2
                ),
                "revenu_mensuel": round(
                    float(stats_data[2]),
                    2
                ),
                "precision_modele": get_model_precision(),
                "devise": "FC",
            },
            "dernier_gps": {
                "latitude": float(last_gps["latitude"]) if last_gps else 0,
                "longitude": float(last_gps["longitude"]) if last_gps else 0,
                "speed": float(last_gps["speed"]) if last_gps else 0,
                "distance_totale_km": (
                    round(float(last_gps["distance_totale"]) or 0, 4)
                    if last_gps else 0
                ),
            },
            "derniers_trajets": derniers_trajets,
        })

    except Exception as error:
        print("Erreur dashboard :", error)

        return jsonify({
            "erreur": "Impossible de charger le dashboard."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()