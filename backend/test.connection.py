import psycopg2


conn = psycopg2.connect(
    host="localhost",
    port="5432",
    database="transport_db",
    user="postgres",
    password="TON_MOT_DE_PASSE"
)


print("Connexion PostgreSQL OK")


conn.close()