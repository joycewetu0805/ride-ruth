import os
import psycopg2 
import psycopg2.extras 
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()
print("DB_HOST =", os.getenv("DB_HOST"))
print("DB_NAME =", os.getenv("DB_NAME"))
print("DB_USER =", os.getenv("DB_USER"))
print("DB_PASSWORD =", os.getenv("DB_PASSWORD"))

def get_connection():
    """
    Ouvre une connexion PostgreSQL.
    En local, les variables sont lues depuis le fichier .env.
    Pendant le déploiement, elles seront définies sur la plateforme.
    """
    database_url = os.getenv("DATABASE_URL")

    if database_url:
        return psycopg2.connect(database_url)

    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "transport_db"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD")
    )


def initialize_database():
    conn = get_connection()
    # On applique le RealDictCursor ici
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id SERIAL PRIMARY KEY,
            heure INTEGER NOT NULL,
            jour_semaine INTEGER,
            trafic INTEGER NOT NULL,
            demande INTEGER NOT NULL,
            distance DOUBLE PRECISION NOT NULL,
            carburant DOUBLE PRECISION NOT NULL,
            prix_carburant DOUBLE PRECISION,
            vitesse_moyenne DOUBLE PRECISION,
            meteo VARCHAR(30) NOT NULL,
            evenement INTEGER DEFAULT 0,
            tarif DOUBLE PRECISION NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gps_positions (
            id SERIAL PRIMARY KEY,
            latitude DOUBLE PRECISION NOT NULL,
            longitude DOUBLE PRECISION NOT NULL,
            speed DOUBLE PRECISION DEFAULT 0,
            distance_segment DOUBLE PRECISION DEFAULT 0,
            distance_totale DOUBLE PRECISION DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    cursor.close()
    conn.close()


def save_prediction(data):
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("""
        INSERT INTO predictions (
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
            tarif
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (
        data["heure"],
        data["jour_semaine"],
        data["trafic"],
        data["demande"],
        data["distance"],
        data["carburant"],
        data["prix_carburant"],
        data["vitesse_moyenne"],
        data["meteo"],
        data["evenement"],
        data["tarif"],
    ))

    # Note : RealDictCursor retourne un dictionnaire, ex: {'id': 1}
    prediction_id = cursor.fetchone()['id']

    conn.commit()
    cursor.close()
    conn.close()

    return prediction_id


def save_gps(
    latitude,
    longitude,
    speed,
    distance_segment=0,
    distance_totale=0
):
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("""
        INSERT INTO gps_positions (
            latitude,
            longitude,
            speed,
            distance_segment,
            distance_totale
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """, (
        latitude,
        longitude,
        speed,
        distance_segment,
        distance_totale,
    ))

    # On récupère l'ID via la clé du dictionnaire
    gps_id = cursor.fetchone()['id']

    conn.commit()
    cursor.close()
    conn.close()

    return gps_id


def get_last_gps():
    conn = get_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)

    cursor.execute("""
        SELECT
            latitude,
            longitude,
            speed,
            created_at,
            distance_segment,
            distance_totale
        FROM gps_positions
        ORDER BY id DESC
        LIMIT 1
    """)

    row = cursor.fetchone()

    cursor.close()
    conn.close()


    return row
