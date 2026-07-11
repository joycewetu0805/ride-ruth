"""
Météo temps réel pour la tarification.

Récupère la météo actuelle à Kinshasa via Open-Meteo (gratuit, sans clé) et la
convertit dans les catégories du modèle : "normal", "chaud", "pluie".

En cas d'indisponibilité (réseau coupé, API en erreur…), on retombe
gracieusement sur "normal" pour ne jamais bloquer une prédiction.
"""

import requests


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Coordonnées par défaut : centre de Kinshasa.
KINSHASA_LAT = -4.325
KINSHASA_LON = 15.322

# Seuil de forte chaleur (°C) au-delà duquel on considère la météo "chaud".
SEUIL_CHALEUR = 32.0

# Codes météo Open-Meteo (WMO) correspondant à de la pluie / averses / orages.
CODES_PLUIE = {
    51, 53, 55, 56, 57,        # bruine
    61, 63, 65, 66, 67,        # pluie
    80, 81, 82,                # averses
    95, 96, 99,                # orages
}


def map_weather(temperature, precipitation, weather_code):
    """
    Convertit des mesures brutes en catégorie du modèle.
    Fonction pure (facilement testable, sans réseau).
    """
    try:
        code = int(weather_code) if weather_code is not None else None
    except (TypeError, ValueError):
        code = None

    pluie = (precipitation is not None and float(precipitation) > 0) or (
        code in CODES_PLUIE
    )
    if pluie:
        return "pluie"

    if temperature is not None and float(temperature) >= SEUIL_CHALEUR:
        return "chaud"

    return "normal"


def get_current_weather(lat=KINSHASA_LAT, lon=KINSHASA_LON, timeout=8):
    """
    Interroge Open-Meteo et renvoie un dictionnaire :
        {"meteo": "...", "temperature": ..., "precipitation": ...,
         "weather_code": ..., "source": "open-meteo" | "fallback"}
    Ne lève jamais d'exception : en cas d'erreur, renvoie un repli "normal".
    """
    try:
        response = requests.get(
            OPEN_METEO_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,precipitation,weather_code",
            },
            timeout=timeout,
        )
        response.raise_for_status()

        current = response.json().get("current", {})
        temperature = current.get("temperature_2m")
        precipitation = current.get("precipitation")
        weather_code = current.get("weather_code")

        return {
            "meteo": map_weather(temperature, precipitation, weather_code),
            "temperature": temperature,
            "precipitation": precipitation,
            "weather_code": weather_code,
            "source": "open-meteo",
        }
    except Exception:  # noqa: BLE001 — on ne veut jamais casser une prédiction
        return {
            "meteo": "normal",
            "temperature": None,
            "precipitation": None,
            "weather_code": None,
            "source": "fallback",
        }
