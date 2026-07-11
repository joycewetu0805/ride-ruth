import random
import time

import requests


API_URL = "http://127.0.0.1:5000/gps"

latitude = -4.325
longitude = 15.322


while True:
    latitude += random.uniform(-0.00008, 0.00008)
    longitude += random.uniform(-0.00008, 0.00008)

    speed = random.randint(15, 55)

    gps_payload = {
        "latitude": round(latitude, 7),
        "longitude": round(longitude, 7),
        "speed": speed,
    }

    try:
        response = requests.post(
            API_URL,
            json=gps_payload,
            timeout=10,
        )

        print(
            "Statut :",
            response.status_code,
            "| Réponse :",
            response.json(),
        )

    except requests.RequestException as error:
        print("Erreur de connexion à l'API :", error)

    time.sleep(5)