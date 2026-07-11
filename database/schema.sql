-- Schéma de référence de la base PostgreSQL du projet.
-- Ces tables sont créées automatiquement au démarrage par backend/database.py
-- (initialize_database). Ce fichier sert de documentation et de référence.

-- Prédictions de tarif enregistrées.
CREATE TABLE IF NOT EXISTS predictions (
    id              SERIAL PRIMARY KEY,
    heure           INTEGER NOT NULL,
    jour_semaine    INTEGER,
    trafic          INTEGER NOT NULL,
    demande         INTEGER NOT NULL,
    distance        DOUBLE PRECISION NOT NULL,
    carburant       DOUBLE PRECISION NOT NULL,
    prix_carburant  DOUBLE PRECISION,
    vitesse_moyenne DOUBLE PRECISION,
    meteo           VARCHAR(30) NOT NULL,
    evenement       INTEGER DEFAULT 0,
    tarif_base_ht   DOUBLE PRECISION,   -- tarif de base HT (sortie du modèle)
    tarif_ht        DOUBLE PRECISION,   -- HT après coefficients dynamiques
    tva             DOUBLE PRECISION,   -- TVA 16 %
    tarif           DOUBLE PRECISION NOT NULL,  -- montant final TTC
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Positions GPS reçues (ESP32 + NEO-6M ou simulateur).
CREATE TABLE IF NOT EXISTS gps_positions (
    id               SERIAL PRIMARY KEY,
    latitude         DOUBLE PRECISION NOT NULL,
    longitude        DOUBLE PRECISION NOT NULL,
    speed            DOUBLE PRECISION DEFAULT 0,
    distance_segment DOUBLE PRECISION DEFAULT 0,
    distance_totale  DOUBLE PRECISION DEFAULT 0,
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
